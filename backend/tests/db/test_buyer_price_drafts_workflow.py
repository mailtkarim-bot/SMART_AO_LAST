"""Local synthetic HTTP/PostgreSQL proof for private, durable price drafts."""

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
from app.interfaces.http.routes.patron_financial_reports import build_patron_financial_report_router
from app.modules.membership.application.financial_report import PatronFinancialReportService
from app.modules.membership.infrastructure.financial_report_reader import (
    SqlAlchemyFinancialReportReader,
)
from app.modules.pricing.infrastructure.models.financial import (
    FinancialReportLineRecord,
    FinancialReportSnapshotRecord,
)
from app.platform.security.authorization import AuthorizationPolicy
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.application.test_financial_report_draft_lines import _seed_draft


@pytest.fixture(autouse=True)
def clean_records(database_engine):
    with database_engine.begin() as connection:
        connection.execute(sa.text("TRUNCATE TABLE tenants, identities CASCADE"))


def _seed_source(session_factory):
    actor, case_id, report_id, _ = _seed_draft(session_factory)
    now = datetime.now(UTC)
    actor = replace(actor, authenticated_at=now, mfa_verified_at=now)
    line_id = uuid4()
    with session_factory.begin() as session:
        report = session.get(FinancialReportSnapshotRecord, report_id)
        report.state = "PUBLISHED"
        report.published_at = now
        report.aggregate_revision = 2
        report.sales_total_minor = 2000
        session.add(
            FinancialReportLineRecord(
                id=line_id,
                tenant_id=actor.tenant_id,
                snapshot_id=report_id,
                category="SALES",
                label="PRIVATE_SOURCE_LABEL",
                quantity_decimal="2",
                unit="jour",
                amount_minor=2000,
            )
        )
    return actor, case_id, report_id, line_id


def _client(session_factory, actor, native_storage=None):
    policy = AuthorizationPolicy()
    service = PatronFinancialReportService(
        reader=SqlAlchemyFinancialReportReader(session_factory), policy=policy
    )
    runtime = ConsultationSecurityRuntime(
        context_resolver=cast(Any, SimpleNamespace(resolve=lambda **kwargs: actor)), policy=policy
    )
    from app.modules.membership.application.buyer_price_drafts import PatronBuyerPriceDraftService
    from app.modules.membership.application.financial_report_draft import (
        CreateFinancialReportDraftHandler,
        PatronFinancialReportDraftCreationService,
    )
    from app.modules.membership.application.financial_report_lines import (
        PatronFinancialReportLineService,
        financial_report_line_handlers,
    )
    from app.modules.membership.application.financial_report_publication import (
        PatronFinancialReportPublicationService,
    )
    from app.modules.membership.application.financial_report_publication_handler import (
        PublishFinancialReportHandler,
    )
    from app.modules.membership.infrastructure.buyer_price_drafts import (
        SaveBuyerPriceDraftHandler,
        SqlAlchemyBuyerPriceDraftReader,
    )
    from app.modules.membership.infrastructure.buyer_price_release import ReleaseBuyerPriceHandler
    from app.modules.membership.infrastructure.financial_draft_case_reader import (
        SqlAlchemyFinancialDraftCaseReader,
    )
    from app.modules.membership.infrastructure.financial_report_snapshot_reader import (
        SqlAlchemyFinancialReportSnapshotReader,
    )
    from app.modules.membership.infrastructure.native_buyer_price import (
        GenerateNativeBuyerPriceHandler,
        ReleaseNativeBuyerPriceHandler,
        SqlAlchemyNativeBuyerPriceReader,
    )
    from app.platform.events.dispatcher import CommandDispatcher

    dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            "GenerateNativeBuyerPrice": GenerateNativeBuyerPriceHandler(native_storage),
            "ReleaseNativeBuyerPrice": ReleaseNativeBuyerPriceHandler(),
            "ReleaseBuyerPrice": ReleaseBuyerPriceHandler(
                SqlAlchemyFinancialReportReader(session_factory)
            ),
            "SaveBuyerPriceDraft": SaveBuyerPriceDraftHandler(
                SqlAlchemyFinancialReportReader(session_factory)
            ),
            "CreateFinancialReportDraft": CreateFinancialReportDraftHandler(),
            "PublishFinancialReport": PublishFinancialReportHandler(),
            **financial_report_line_handlers(),
        },
    )
    prices = PatronBuyerPriceDraftService(
        native_reader=SqlAlchemyNativeBuyerPriceReader(session_factory, native_storage)
        if native_storage
        else None,
        reader=SqlAlchemyBuyerPriceDraftReader(session_factory),
        dispatcher=dispatcher,
        policy=policy,
    )
    snapshots = SqlAlchemyFinancialReportSnapshotReader(session_factory)
    lines = PatronFinancialReportLineService(reader=snapshots, dispatcher=dispatcher, policy=policy)
    drafts = PatronFinancialReportDraftCreationService(
        reader=SqlAlchemyFinancialDraftCaseReader(session_factory),
        dispatcher=dispatcher,
        policy=policy,
    )
    publications = PatronFinancialReportPublicationService(
        reader=snapshots, dispatcher=dispatcher, policy=policy
    )
    app = FastAPI()
    app.include_router(
        build_patron_financial_report_router(
            service=service,
            price_draft_service=prices,
            line_service=lines,
            draft_creation_service=drafts,
            publication_service=publications,
            security_runtime=runtime,
        )
    )
    return TestClient(app, raise_server_exceptions=False)


def test_price_draft_is_saved_once_and_reopened_in_a_new_http_session(session_factory):
    actor, case_id, report_id, line_id = _seed_source(session_factory)
    client = _client(session_factory, actor)
    headers = {"Authorization": "Bearer synthetic-test-session"}
    base = f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}"
    selection = {
        "expected_revision": 2,
        "items": [
            {
                "source_line_id": str(line_id),
                "lot_reference": "1",
                "buyer_label": "Prestation synthétique",
                "amount_is_ht": False,
                "unit_price_ht_minor": None,
            }
        ],
    }
    preview = client.post(base + "/buyer-price-preview", headers=headers, json=selection)
    assert preview.status_code == 200
    document_id = uuid4()
    command = {
        **selection,
        "document_id": str(document_id),
        "expected_document_version": 0,
        "expected_preview_sha256": preview.json()["content_sha256"],
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "correlation_id": str(uuid4()),
    }
    saved = client.post(base + "/buyer-price-drafts", headers=headers, json=command)
    assert saved.status_code == 201
    replay = client.post(base + "/buyer-price-drafts", headers=headers, json=command)
    assert replay.status_code == 200 and replay.json()["replayed"] is True
    reopened = _client(session_factory, actor)
    catalog = reopened.get(f"/api/v1/patron/cases/{case_id}/buyer-price-drafts", headers=headers)
    assert catalog.status_code == 200
    assert len(catalog.json()["items"]) == 1
    assert catalog.json()["items"][0]["document_id"] == str(document_id)
    assert "amount_minor" not in catalog.text
    version = reopened.get(
        f"/api/v1/patron/cases/{case_id}/buyer-price-drafts/{document_id}/versions/1",
        headers=headers,
    )
    assert version.status_code == 200 and version.headers["cache-control"] == "no-store"
    assert version.json()["state"] == "PRIVATE_DRAFT"
    assert version.json()["preview"] == preview.json()
    assert "PRIVATE_SOURCE_LABEL" not in version.text
    import hashlib
    import json

    file = reopened.get(
        f"/api/v1/patron/cases/{case_id}/buyer-price-drafts/{document_id}/versions/1/file",
        headers=headers,
    )
    assert file.status_code == 200 and file.headers["cache-control"] == "no-store"
    assert hashlib.sha256(file.content).hexdigest() == preview.json()["content_sha256"]
    assert file.headers["x-content-sha256"] == preview.json()["content_sha256"]
    assert "prix-prive-v1.json" in file.headers["content-disposition"]
    assert json.loads(file.content) == {
        key: value for key, value in preview.json().items() if key != "content_sha256"
    }
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 1


def _saved_price(session_factory):
    actor, case_id, report_id, line_id = _seed_source(session_factory)
    client = _client(session_factory, actor)
    headers = {"Authorization": "Bearer synthetic-test-session"}
    base = f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}"
    selection = {
        "expected_revision": 2,
        "items": [
            {
                "source_line_id": str(line_id),
                "lot_reference": "1",
                "buyer_label": "Prestation synthétique",
                "amount_is_ht": False,
                "unit_price_ht_minor": None,
            }
        ],
    }
    preview = client.post(base + "/buyer-price-preview", headers=headers, json=selection).json()
    command = {
        **selection,
        "document_id": str(uuid4()),
        "expected_document_version": 0,
        "expected_preview_sha256": preview["content_sha256"],
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "correlation_id": str(uuid4()),
    }
    assert (
        client.post(base + "/buyer-price-drafts", headers=headers, json=command).status_code == 201
    )
    return SimpleNamespace(
        actor=actor,
        case_id=case_id,
        report_id=report_id,
        line_id=line_id,
        client=client,
        headers=headers,
        base=base,
        command=command,
        preview=preview,
    )


def test_revoked_owner_cannot_read_or_replay_private_price_history(session_factory):
    from app.platform.security.models import TenantMembershipRecord

    saved = _saved_price(session_factory)
    with session_factory.begin() as session:
        member = session.get(TenantMembershipRecord, saved.actor.membership_id)
        member.state = "REVOKED"
        member.revoked_at = datetime.now(UTC)
    assert (
        saved.client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=saved.command
        ).status_code
        == 403
    )
    catalog = saved.client.get(
        f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts", headers=saved.headers
    )
    assert catalog.status_code == 403
    version = saved.client.get(
        f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1",
        headers=saved.headers,
    )
    assert version.status_code == 403
    file = saved.client.get(
        f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1/file",
        headers=saved.headers,
    )
    assert file.status_code == 403


def test_versions_remain_exact_and_stale_or_changed_intentions_do_not_overwrite(session_factory):
    from copy import deepcopy

    saved = _saved_price(session_factory)
    next_command = deepcopy(saved.command)
    next_command.update(
        command_id=str(uuid4()), idempotency_key=str(uuid4()), expected_document_version=1
    )
    next_command["items"][0]["buyer_label"] = "Seconde rédaction privée"
    preview = saved.client.post(
        saved.base + "/buyer-price-preview",
        headers=saved.headers,
        json={key: next_command[key] for key in ("expected_revision", "items")},
    ).json()
    next_command["expected_preview_sha256"] = preview["content_sha256"]
    assert (
        saved.client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=next_command
        ).status_code
        == 201
    )
    stale = {**next_command, "command_id": str(uuid4()), "idempotency_key": str(uuid4())}
    assert (
        saved.client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=stale
        ).status_code
        == 409
    )
    reused = deepcopy(saved.command)
    reused["items"][0]["buyer_label"] = "Clé déjà utilisée avec un autre contenu"
    assert (
        saved.client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=reused
        ).status_code
        == 409
    )
    root = f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
    root += saved.command["document_id"] + "/versions/"
    first = saved.client.get(root + "1", headers=saved.headers).json()
    second = saved.client.get(root + "2", headers=saved.headers).json()
    assert first["preview"] == saved.preview
    assert second["preview"] == preview
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 2
        events = (
            session.execute(
                sa.text(
                    "SELECT payload_json FROM domain_events WHERE event_type='BuyerPriceDraftSaved'"
                )
            )
            .scalars()
            .all()
        )
        assert len(events) == 2
        assert "amount_minor" not in str(events) and "buyer_label" not in str(events)


@pytest.mark.parametrize(
    "change,status", [("hash", 422), ("report_revision", 409), ("duplicate", 422)]
)
def test_source_or_preview_discordance_refuses_before_another_price_version(
    session_factory, change, status
):
    from copy import deepcopy

    saved = _saved_price(session_factory)
    command = deepcopy(saved.command)
    command.update(command_id=str(uuid4()), idempotency_key=str(uuid4()), document_id=str(uuid4()))
    if change == "hash":
        command["expected_preview_sha256"] = "0" * 64
    elif change == "report_revision":
        command["expected_revision"] = 1
    else:
        command["items"].append(dict(command["items"][0]))
    response = saved.client.post(
        saved.base + "/buyer-price-drafts", headers=saved.headers, json=command
    )
    assert response.status_code == status
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_drafts")) == 1
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 1


@pytest.mark.parametrize(
    "role,mfa", [("COLLABORATEUR", True), ("PATRON_DELEGATE", True), ("PATRON_ADMIN", False)]
)
def test_non_owner_or_missing_mfa_cannot_save_list_or_read_private_prices(
    session_factory, role, mfa
):
    from app.platform.security.context import ActorKind

    saved = _saved_price(session_factory)
    actor = replace(
        saved.actor,
        actor_kind=ActorKind(role),
        mfa_verified_at=saved.actor.mfa_verified_at if mfa else None,
    )
    client = _client(session_factory, actor)
    assert (
        client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=saved.command
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts", headers=saved.headers
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1",
            headers=saved.headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1/file",
            headers=saved.headers,
        ).status_code
        == 403
    )


def test_foreign_tenant_cannot_observe_or_replay_a_price_and_ids_stay_tenant_scoped(
    session_factory,
):
    from app.modules.pricing.infrastructure.models.buyer_price_draft import (
        BuyerPriceDraftVersionRecord,
    )

    saved = _saved_price(session_factory)
    peer, case_id, report_id, line_id = _seed_source(session_factory)
    client = _client(session_factory, peer)
    assert (
        client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=saved.command
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts", headers=saved.headers
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1",
            headers=saved.headers,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/{saved.command['document_id']}/versions/1/file",
            headers=saved.headers,
        ).status_code
        == 404
    )
    base = f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}"
    selection = {
        "expected_revision": 2,
        "items": [
            {
                "source_line_id": str(line_id),
                "lot_reference": "2",
                "buyer_label": "Autre tenant",
                "amount_is_ht": False,
                "unit_price_ht_minor": None,
            }
        ],
    }
    preview = client.post(
        base + "/buyer-price-preview", headers=saved.headers, json=selection
    ).json()
    own = {
        **saved.command,
        **selection,
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "expected_preview_sha256": preview["content_sha256"],
    }
    assert (
        client.post(base + "/buyer-price-drafts", headers=saved.headers, json=own).status_code
        == 201
    )
    opened = client.get(
        f"/api/v1/patron/cases/{case_id}/buyer-price-drafts/{own['document_id']}/versions/1",
        headers=saved.headers,
    ).json()
    assert opened["preview"] == preview and opened["preview"]["case_id"] == str(case_id)
    with session_factory() as session:
        row = session.scalar(
            sa.select(BuyerPriceDraftVersionRecord).where(
                BuyerPriceDraftVersionRecord.tenant_id == peer.tenant_id
            )
        )
        text, digest = row.content_text, row.content_sha256
    with pytest.raises(sa.exc.IntegrityError), session_factory.begin() as session:
        session.add(
            BuyerPriceDraftVersionRecord(
                id=uuid4(),
                tenant_id=peer.tenant_id,
                document_id=own["document_id"],
                case_id=case_id,
                version=2,
                report_id=saved.report_id,
                report_revision=2,
                content_text=text,
                content_sha256=digest,
                patron_membership_id=peer.membership_id,
            )
        )


def test_published_source_mutation_is_refused_and_saved_bytes_remain_exact(session_factory):
    saved = _saved_price(session_factory)
    with pytest.raises(sa.exc.DBAPIError, match="APPEND_ONLY"), session_factory.begin() as session:
        line = session.get(FinancialReportLineRecord, saved.line_id)
        line.amount_minor = 2001
    path = f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
    view = saved.client.get(
        path + saved.command["document_id"] + "/versions/1", headers=saved.headers
    ).json()
    assert view["source_state"] == "EXACT_PUBLISHED" and view["preview"] == saved.preview
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 1


def test_price_history_is_append_only_and_nonempty_downgrade_is_refused(session_factory):
    from alembic import command
    from alembic.config import Config
    from tests.support.database import ALEMBIC_INI, DATABASE_URL

    saved = _saved_price(session_factory)
    for statement in (
        "UPDATE buyer_price_draft_versions SET report_revision=3",
        "DELETE FROM buyer_price_draft_versions",
    ):
        with (
            pytest.raises(sa.exc.DBAPIError, match="append-only"),
            session_factory.begin() as session,
        ):
            session.execute(sa.text(statement))
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    with pytest.raises(RuntimeError, match="BUYER_PRICE_DRAFT_HISTORY_DOWNGRADE_REFUSED"):
        command.downgrade(config, "20261115_0148")
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT version_num FROM alembic_version")) == "20261129_0154"
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 1
    assert (
        saved.client.get(
            f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts", headers=saved.headers
        ).status_code
        == 200
    )


def test_empty_price_migration_roundtrip_preserves_existing_financial_data(session_factory):
    from alembic import command
    from alembic.config import Config
    from tests.support.database import ALEMBIC_INI, DATABASE_URL

    _seed_source(session_factory)
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    command.downgrade(config, "20261115_0148")
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM financial_report_snapshots")) == 1
    command.upgrade(config, "head")
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT version_num FROM alembic_version")) == "20261129_0154"
        assert session.scalar(sa.text("SELECT count(*) FROM financial_report_snapshots")) == 1


def test_concurrent_price_versions_have_one_winner_without_overwrite(session_factory):
    from concurrent.futures import ThreadPoolExecutor
    from copy import deepcopy

    saved = _saved_price(session_factory)
    commands = []
    for label in ("Version concurrente A", "Version concurrente B"):
        request = deepcopy(saved.command)
        request.update(
            command_id=str(uuid4()), idempotency_key=str(uuid4()), expected_document_version=1
        )
        request["items"][0]["buyer_label"] = label
        preview = saved.client.post(
            saved.base + "/buyer-price-preview",
            headers=saved.headers,
            json={key: request[key] for key in ("expected_revision", "items")},
        ).json()
        request["expected_preview_sha256"] = preview["content_sha256"]
        commands.append(request)

    def send(request):
        return (
            _client(session_factory, saved.actor)
            .post(saved.base + "/buyer-price-drafts", headers=saved.headers, json=request)
            .status_code
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = list(executor.map(send, commands))
    assert sorted(statuses) == [201, 409]
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT count(*) FROM buyer_price_draft_versions")) == 2


def test_new_published_report_creates_fresh_price_version_without_rewriting_old_sources(
    session_factory,
):
    from copy import deepcopy

    saved = _saved_price(session_factory)

    def identity():
        return {
            "command_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "correlation_id": str(uuid4()),
        }

    collection = f"/api/v1/patron/cases/{saved.case_id}/financial-reports"
    created = saved.client.post(
        collection + "/drafts",
        headers=saved.headers,
        json={**identity(), "currency_code": "EUR", "ruleset_version": 1},
    )
    assert created.status_code == 201
    report_id = created.json()["aggregate_refs"][0]["aggregate_id"]
    added = saved.client.post(
        collection + f"/{report_id}/lines",
        headers=saved.headers,
        json={
            **identity(),
            "expected_revision": 0,
            "category": "SALES",
            "label": "Vente révisée synthétique privée",
            "quantity_decimal": "1",
            "unit": "forfait",
            "amount_minor": 2500,
        },
    )
    assert added.status_code == 201
    published = saved.client.post(
        collection + f"/{report_id}/publications",
        headers=saved.headers,
        json={**identity(), "expected_revision": 1},
    )
    assert published.status_code == 201
    old_review = saved.client.get(
        f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
        f"{saved.command['document_id']}/versions/1/commercial-review",
        headers=saved.headers,
    )
    assert old_review.json() == {"detail": "BUYER_PRICE_SOURCE_UNKNOWN"}
    source = saved.client.get(collection + f"/{report_id}", headers=saved.headers).json()
    request = deepcopy(saved.command)
    request.update(**identity(), expected_document_version=1)
    request["items"] = [
        {
            "source_line_id": source["lines"][0]["line_id"],
            "lot_reference": "1",
            "buyer_label": "Nouvelle offre privée déclarée",
            "amount_is_ht": True,
            "unit_price_ht_minor": 2500,
        }
    ]
    base = collection + f"/{report_id}"
    preview = saved.client.post(
        base + "/buyer-price-preview",
        headers=saved.headers,
        json={key: request[key] for key in ("expected_revision", "items")},
    ).json()
    request["expected_preview_sha256"] = preview["content_sha256"]
    result = saved.client.post(base + "/buyer-price-drafts", headers=saved.headers, json=request)
    assert result.status_code == 201
    root = (
        f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
        + saved.command["document_id"]
        + "/versions/"
    )
    previous = saved.client.get(root + "1", headers=saved.headers).json()
    current = saved.client.get(root + "2", headers=saved.headers).json()
    assert previous["preview"] == saved.preview
    assert current["preview"] == preview and current["reference"]["report_id"] == report_id
    assert current["preview"]["lines"][0]["amount_basis"] == "HT"
    assert current["state"] == "PRIVATE_DRAFT" and current["preview"]["gate_effect"] == "NONE"

    review = saved.client.get(root + "2/commercial-review", headers=saved.headers)
    assert review.status_code == 200 and review.json()["lines"][0]["total_ht_minor"] == 2500

    request.update(**identity(), expected_document_version=2)
    assert (
        saved.client.post(
            base + "/buyer-price-drafts", headers=saved.headers, json=request
        ).status_code
        == 201
    )
    assert saved.client.get(root + "2/commercial-review", headers=saved.headers).json() == {
        "detail": "BUYER_PRICE_SOURCE_UNKNOWN"
    }
    assert saved.client.get(root + "2", headers=saved.headers).json()["preview"] == preview


def test_human_release_persists_the_exact_two_hashes_and_replays(session_factory):
    import hashlib
    from copy import deepcopy

    from app.modules.membership.application.buyer_price_draft_commands import (
        ReleaseBuyerPriceCommand,
    )
    from app.modules.membership.application.buyer_price_preview import project_commercial_price
    from app.modules.membership.infrastructure.buyer_price_release import ReleaseBuyerPriceHandler
    from app.platform.events.dispatcher import CommandContext, CommandDispatcher

    saved = _saved_price(session_factory)
    request = deepcopy(saved.command)
    request.update(
        command_id=str(uuid4()), idempotency_key=str(uuid4()), expected_document_version=1
    )
    request["items"][0].update(amount_is_ht=True, unit_price_ht_minor=1000)
    preview = saved.client.post(
        saved.base + "/buyer-price-preview",
        headers=saved.headers,
        json={key: request[key] for key in ("expected_revision", "items")},
    ).json()
    request["expected_preview_sha256"] = preview["content_sha256"]
    assert (
        saved.client.post(
            saved.base + "/buyer-price-drafts", headers=saved.headers, json=request
        ).status_code
        == 201
    )
    commercial = project_commercial_price(preview)
    command = ReleaseBuyerPriceCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        case_id=saved.case_id,
        document_id=saved.command["document_id"],
        version=2,
        expected_case_revision=1,
        expected_private_sha256=preview["content_sha256"],
        expected_commercial_sha256=hashlib.sha256(commercial).hexdigest(),
        human_confirmed=True,
        justification="Relecture synthétique des octets commerciaux",
    )
    context = CommandContext(
        tenant_id=saved.actor.tenant_id,
        actor_id=saved.actor.actor_id,
        actor_kind="PATRON_ADMIN",
        received_at=datetime.now(UTC),
        identity_id=saved.actor.identity_id,
        membership_id=saved.actor.membership_id,
        case_id=saved.case_id,
    )
    dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            "ReleaseBuyerPrice": ReleaseBuyerPriceHandler(
                SqlAlchemyFinancialReportReader(session_factory)
            )
        },
    )
    first = dispatcher.dispatch(command=command, context=context)
    assert first.result_code == "BUYER_PRICE_RELEASE_RECORDED"
    assert dispatcher.dispatch(command=command, context=context).replayed
    from app.modules.submission.infrastructure.buyer_price import read_released_price
    from app.platform.events.dispatcher import CommandExecutionError

    with session_factory.begin() as session:
        entry, exported = read_released_price(
            session=session,
            tenant_id=saved.actor.tenant_id,
            case_id=saved.case_id,
            release_id=command.command_id,
        )
        assert exported == commercial
        assert (
            entry["sha256"]
            == hashlib.sha256(exported).hexdigest()
            == command.expected_commercial_sha256
        )
        assert entry["archive_path"] == "buyer-price.json"
        assert b"PRIVATE_SOURCE_LABEL" not in exported
        with pytest.raises(CommandExecutionError, match="BUYER_PRICE_RELEASE_UNKNOWN"):
            read_released_price(
                session=session,
                tenant_id=uuid4(),
                case_id=saved.case_id,
                release_id=command.command_id,
            )
    endpoint = f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
    endpoint += saved.command["document_id"] + "/versions/2/releases"
    body = command.model_dump(mode="json", exclude={"case_id", "document_id", "version"})
    response = saved.client.post(endpoint, headers=saved.headers, json=body)
    assert response.status_code == 200 and response.json()["replayed"] is True
    stale_context = {
        **body,
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "expected_case_revision": 0,
    }
    assert saved.client.post(endpoint, headers=saved.headers, json=stale_context).status_code == 422
    listed = saved.client.get(endpoint, headers=saved.headers)
    assert listed.status_code == 200 and len(listed.json()["items"]) == 1
    assert listed.json()["items"][0]["commercial_sha256"] == body["expected_commercial_sha256"]
    wrong = {
        **body,
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "expected_commercial_sha256": "0" * 64,
    }
    assert saved.client.post(endpoint, headers=saved.headers, json=wrong).status_code == 422
    missing = {
        **body,
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "human_confirmed": False,
    }
    assert saved.client.post(endpoint, headers=saved.headers, json=missing).status_code == 422
    with session_factory() as session:
        row = session.execute(
            sa.text(
                "SELECT private_sha256, commercial_sha256, commercial_content "
                "FROM buyer_price_release_acts"
            )
        ).one()
        assert row.private_sha256 == preview["content_sha256"]
        assert row.commercial_content.encode("utf-8") == commercial

    from alembic import command as migrations
    from alembic.config import Config
    from tests.support.database import ALEMBIC_INI, DATABASE_URL

    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    with pytest.raises(RuntimeError, match="BUYER_PRICE_RELEASE_HISTORY_DOWNGRADE_REFUSED"):
        migrations.downgrade(config, "20261116_0149")

    from app.platform.security.context import ActorKind
    from app.platform.security.models import TenantMembershipRecord

    for role in (ActorKind.COLLABORATEUR, ActorKind.PATRON_DELEGATE):
        restricted = _client(session_factory, replace(saved.actor, actor_kind=role))
        assert restricted.post(endpoint, headers=saved.headers, json=body).status_code == 403
        assert restricted.get(endpoint, headers=saved.headers).status_code == 403
    no_mfa = _client(session_factory, replace(saved.actor, mfa_verified_at=None))
    assert no_mfa.post(endpoint, headers=saved.headers, json=body).status_code == 403
    assert no_mfa.get(endpoint, headers=saved.headers).status_code == 403
    peer, _, _, _ = _seed_source(session_factory)
    foreign = _client(session_factory, peer)
    assert foreign.post(endpoint, headers=saved.headers, json=body).status_code == 404
    assert foreign.get(endpoint, headers=saved.headers).status_code == 404
    with session_factory.begin() as session:
        member = session.get(TenantMembershipRecord, saved.actor.membership_id)
        member.state = "REVOKED"
        member.revoked_at = datetime.now(UTC)
    assert saved.client.post(endpoint, headers=saved.headers, json=body).status_code == 403
    assert saved.client.get(endpoint, headers=saved.headers).status_code == 403

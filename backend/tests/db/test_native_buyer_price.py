import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.dce.infrastructure.models.consultation import ConsultationRecord
from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.membership.infrastructure.native_price_xlsx import inspect_native_price
from app.modules.pricing.infrastructure.models.native_buyer_price import (
    native_price_artifacts as artifacts,
)
from app.modules.pricing.infrastructure.models.native_buyer_price import (
    native_price_releases as releases,
)
from app.modules.submission.infrastructure.buyer_price import read_released_price
from app.platform.events.dispatcher import CommandExecutionError
from openpyxl import load_workbook
from tests.application.test_native_price_xlsx import template
from tests.db.test_buyer_price_drafts_workflow import _client, _seed_source


class Storage:
    def __init__(self, raw):
        self.raw = raw

    def read_verified_bytes(self, *, storage_key, max_bytes):
        if len(self.raw) > max_bytes:
            raise ValueError("LIMIT")
        return self.raw


def client_for(session_factory, actor, *, native_storage):
    client = _client(session_factory, actor, native_storage=native_storage)
    client.headers.update({"Authorization": "Bearer native-price-fixture"})
    return client


@pytest.fixture
def native(session_factory):
    actor, case, report, line = _seed_source(session_factory)
    now = datetime.now(UTC)
    consult, version, doc, staged = uuid4(), uuid4(), uuid4(), uuid4()
    raw = template()
    sha = sha256(raw).hexdigest()
    storage = Storage(raw)
    with session_factory.begin() as s:
        s.add(
            ConsultationRecord(
                id=consult,
                tenant_id=actor.tenant_id,
                aggregate_revision=0,
                functional_identity_hash=sha,
                buyer_legal_name="Buyer fixture",
                object_label="Native price fixture",
                source_channel="TEST",
                source_received_at=now,
                lifecycle="OPEN",
                freshness="CURRENT",
                metadata_history_json=[],
            )
        )
        s.flush()
        s.add(
            DceVersionRecord(
                id=version,
                tenant_id=actor.tenant_id,
                consultation_id=consult,
                aggregate_revision=1,
                corpus_hash=sha,
                provenance_channel="TEST",
                source_received_at=now,
                lifecycle="ADMITTED",
                integrity="VERIFIED",
                classification_readiness="UNCLASSIFIED",
                analysis_readiness="NOT_READY",
            )
        )
        s.flush()
        s.add(
            DceStagedObjectRecord(
                id=staged,
                tenant_id=actor.tenant_id,
                consultation_id=consult,
                storage_key=f"native/{staged}",
                original_filename="DPGF.xlsx",
                expected_byte_size=len(raw),
                actual_byte_size=len(raw),
                sha256=sha,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                source_channel="TEST",
                state="CONSUMED",
                scan_verdict="CLEAN",
                scanner_name="fixture",
                scanner_signature_version="fixture",
                scanned_at=now,
                expires_at=now + timedelta(days=1),
                consumed_by_dce_version_id=version,
                consumed_at=now,
            )
        )
        s.flush()
        s.add(
            DceDocumentRecord(
                id=doc,
                tenant_id=actor.tenant_id,
                dce_version_id=version,
                storage_object_id=staged,
                storage_key=f"native/{staged}",
                original_filename="DPGF.xlsx",
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                byte_size=len(raw),
                sha256=sha,
                received_from="Fixture buyer",
            )
        )
        c = s.get(CaseRecord, case)
        c.applicable_dce_version_id = version
        c.dce_freshness = "CURRENT"
        c.scope_fingerprint = "f" * 64
        s.flush()
        case_revision = c.aggregate_revision
    regions = {
        r["locator"]: {"locator": r["locator"], "expected_xml_sha256": r["expected_xml_sha256"]}
        for r in inspect_native_price(raw)["regions"]
    }
    data = dict(
        command_id=str(uuid4()),
        idempotency_key=str(uuid4()),
        document_id=str(uuid4()),
        expected_version=0,
        expected_case_revision=case_revision,
        report_id=str(report),
        expected_report_revision=2,
        template=dict(document_id=str(doc), dce_version_id=str(version), sha256=sha),
        items=[
            dict(
                source_line_id=str(line),
                lot_reference="1",
                buyer_label="Buyer line",
                amount_is_ht=True,
                unit_price_ht_minor=1000,
            )
        ],
        bindings=[
            {
                **regions["Prix!" + cell],
                "source_line_id": None if kind == "SELECTED_TOTAL_HT" else str(line),
                "value_kind": kind,
            }
            for cell, kind in [
                ("F2", "QUANTITY"),
                ("G2", "UNIT_PRICE_HT"),
                ("H2", "TOTAL_HT"),
                ("H4", "SELECTED_TOTAL_HT"),
            ]
        ],
    )
    return SimpleNamespace(
        actor=actor,
        case=case,
        report=report,
        line=line,
        version=version,
        doc=doc,
        raw=raw,
        storage=storage,
        data=data,
        client=client_for(session_factory, actor, native_storage=storage),
        base=f"/api/v1/patron/cases/{case}",
    )


def release_body(view):
    return dict(
        command_id=str(uuid4()),
        idempotency_key=str(uuid4()),
        expected_case_revision=view["case_revision"],
        expected_private_sha256=view["source_sha256"],
        expected_commercial_sha256=view["sha256"],
        human_confirmed=True,
        justification="Exact native price fixture reviewed",
    )


def test_native_file_generation_reading_release_and_exact_package_resolution(
    native, session_factory
):
    n = native
    path = n.base + "/native-price-drafts"
    r = n.client.post(path, json=n.data)
    assert r.status_code == 201, r.text
    assert n.client.post(path, json=n.data).json()["replayed"] is True
    aid = n.data["command_id"]
    v = n.client.get(path + "/" + aid)
    assert v.status_code == 200, v.text
    view = v.json()
    assert (
        view["version"] == 1
        and view["source_state"] == "CURRENT"
        and not view["missing"]
        and not view["release_acts"]
    )
    assert "PRIVATE_SOURCE_LABEL" not in json.dumps(view) and "gross_margin" not in json.dumps(view)
    file = n.client.get(path + "/" + aid + "/file")
    assert file.status_code == 200 and sha256(file.content).hexdigest() == view["sha256"]
    sheet = load_workbook(BytesIO(file.content)).active
    assert [sheet[c].value for c in ["F2", "G2", "H2", "H4"]] == [2, 10, 20, 20]
    assert sheet["E4"].value == "=SUM(E2:E3)"
    with session_factory.begin() as s, pytest.raises(CommandExecutionError):
        read_released_price(
            session=s, tenant_id=n.actor.tenant_id, case_id=n.case, release_id=UUID(aid)
        )
    body = release_body(view)
    r = n.client.post(path + "/" + aid + "/releases", json=body)
    assert r.status_code == 201, r.text
    assert n.client.post(path + "/" + aid + "/releases", json=body).json()["replayed"] is True
    with session_factory.begin() as s:
        entry, content = read_released_price(
            session=s,
            tenant_id=n.actor.tenant_id,
            case_id=n.case,
            release_id=UUID(body["command_id"]),
        )
        assert (
            entry["archive_path"] == "buyer-price.xlsx"
            and entry["sha256"] == view["sha256"]
            and content == file.content
        )
        assert (
            s.scalar(
                sa.select(sa.func.count())
                .select_from(releases)
                .where(releases.c.tenant_id == n.actor.tenant_id, releases.c.case_id == n.case)
            )
            == 1
        )
    assert (
        n.client.get(path + "/" + aid).json()["release_acts"][0]["content_sha256"] == view["sha256"]
    )


def test_native_unknowns_remain_blank_and_cannot_be_released(native):
    n = native
    n.data["items"][0]["unit_price_ht_minor"] = None
    r = n.client.post(n.base + "/native-price-drafts", json=n.data)
    assert r.status_code == 201, r.text
    view = n.client.get(n.base + "/native-price-drafts/" + n.data["command_id"]).json()
    assert view["missing"]
    r = n.client.post(
        n.base + "/native-price-drafts/" + n.data["command_id"] + "/releases",
        json=release_body(view),
    )
    assert r.status_code == 422 and r.json()["detail"] == "PRIVATE_PRICE_DRAFT_REJECTED"
    raw = n.client.get(n.base + "/native-price-drafts/" + n.data["command_id"] + "/file").content
    assert load_workbook(BytesIO(raw)).active["G2"].value is None


@pytest.mark.parametrize("change", ["price_version", "case_scope", "dce", "publication"])
def test_old_native_release_cannot_be_transferred_after_replacement(
    native, session_factory, change
):
    n = native
    path = n.base + "/native-price-drafts"
    assert n.client.post(path, json=n.data).status_code == 201
    view = n.client.get(path + "/" + n.data["command_id"]).json()
    body = release_body(view)
    assert (
        n.client.post(path + "/" + n.data["command_id"] + "/releases", json=body).status_code == 201
    )
    if change == "price_version":
        data = {
            **n.data,
            "command_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "expected_version": 1,
        }
        assert n.client.post(path, json=data).status_code == 201
        fresh = n.client.get(path + "/" + data["command_id"]).json()
        assert fresh["version"] == 2 and fresh["release_acts"] == []
    else:
        with session_factory.begin() as s:
            c = s.get(CaseRecord, n.case)
            if change == "case_scope":
                c.scope_fingerprint = "e" * 64
                c.aggregate_revision += 1
            elif change == "dce":
                c.applicable_dce_version_id = None
                c.aggregate_revision += 1
            else:
                from app.modules.pricing.infrastructure.models.financial import (
                    FinancialReportSnapshotRecord,
                )

                old = s.get(FinancialReportSnapshotRecord, n.report)
                values = {col.name: getattr(old, col.name) for col in old.__table__.columns}
                values.update(id=uuid4(), published_at=datetime.now(UTC) + timedelta(seconds=1))
                s.add(FinancialReportSnapshotRecord(**values))
    assert n.client.get(path + "/" + n.data["command_id"]).json()["source_state"] == "STALE"
    with session_factory.begin() as s, pytest.raises(CommandExecutionError):
        read_released_price(
            session=s,
            tenant_id=n.actor.tenant_id,
            case_id=n.case,
            release_id=UUID(body["command_id"]),
        )


def test_native_rbac_tenant_integrity_history_and_fresh_human_decision(native, session_factory):
    from app.platform.security.context import ActorKind

    n = native
    path = n.base + "/native-price-drafts"
    assert n.client.post(path, json=n.data).status_code == 201
    view = n.client.get(path + "/" + n.data["command_id"]).json()
    for actor in [
        replace(n.actor, actor_kind=ActorKind.COLLABORATEUR),
        replace(n.actor, mfa_verified_at=None),
    ]:
        client = client_for(session_factory, actor, native_storage=n.storage)
        assert client.get(path).status_code == 403
        assert client.get(path + "/" + n.data["command_id"] + "/file").status_code == 403
        assert (
            client.post(
                path + "/" + n.data["command_id"] + "/releases", json=release_body(view)
            ).status_code
            == 403
        )
    peer, _, _, _ = _seed_source(session_factory)
    foreign = client_for(session_factory, peer, native_storage=n.storage)
    assert foreign.get(path + "/" + n.data["command_id"]).status_code == 404
    assert foreign.get(path + "/" + n.data["command_id"] + "/file").status_code == 404
    patches: list[dict[str, object]] = [
        {"human_confirmed": False},
        {"expected_commercial_sha256": "0" * 64},
        {"expected_case_revision": 0},
    ]
    for patch in patches:
        assert (
            n.client.post(
                path + "/" + n.data["command_id"] + "/releases",
                json={**release_body(view), **patch},
            ).status_code
            == 422
        )
    with pytest.raises(sa.exc.DBAPIError), session_factory.begin() as s:
        s.execute(
            artifacts.update()
            .where(
                artifacts.c.tenant_id == n.actor.tenant_id,
                artifacts.c.id == UUID(n.data["command_id"]),
            )
            .values(content=b"changed")
        )
    with session_factory() as s:
        assert (
            s.scalar(
                sa.select(sa.func.count())
                .select_from(releases)
                .where(releases.c.tenant_id == n.actor.tenant_id, releases.c.case_id == n.case)
            )
            == 0
        )


def test_native_history_cannot_be_downgraded_or_rewritten(native, session_factory):
    from alembic import command
    from alembic.config import Config
    from tests.support.database import ALEMBIC_INI, DATABASE_URL

    n = native
    assert n.client.post(n.base + "/native-price-drafts", json=n.data).status_code == 201
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    with pytest.raises(RuntimeError, match="NATIVE_PRICE_HISTORY_DOWNGRADE_REFUSED"):
        command.downgrade(config, "20261126_0153")
    assert n.client.get(n.base + "/native-price-drafts/" + n.data["command_id"]).status_code == 200


def test_native_concurrent_versions_have_one_winner_without_overwriting(native, session_factory):
    from concurrent.futures import ThreadPoolExecutor

    n = native
    commands = [
        {**n.data, "command_id": str(uuid4()), "idempotency_key": str(uuid4())} for _ in range(2)
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(
            pool.map(
                lambda data: n.client.post(n.base + "/native-price-drafts", json=data), commands
            )
        )
    assert sorted(r.status_code for r in responses) == [201, 409]
    with session_factory() as s:
        rows = s.execute(
            sa.select(artifacts.c.version).where(
                artifacts.c.tenant_id == n.actor.tenant_id,
                artifacts.c.document_id == UUID(n.data["document_id"]),
            )
        ).all()
        assert rows == [(1,)]


def test_native_template_tampering_or_unsupported_currency_has_no_artifact_effect(
    native, session_factory
):
    n = native
    n.storage.raw = b"changed"
    assert n.client.post(n.base + "/native-price-drafts", json=n.data).status_code == 422
    with session_factory() as s:
        assert (
            s.scalar(
                sa.select(sa.func.count())
                .select_from(artifacts)
                .where(artifacts.c.tenant_id == n.actor.tenant_id)
            )
            == 0
        )
    n.storage.raw = n.raw
    from app.modules.pricing.infrastructure.models.financial import FinancialReportSnapshotRecord

    with session_factory.begin() as s:
        old = s.get(FinancialReportSnapshotRecord, n.report)
        values = {c.name: getattr(old, c.name) for c in old.__table__.columns}
        new = uuid4()
        values.update(
            id=new, currency_code="USD", published_at=datetime.now(UTC) + timedelta(seconds=1)
        )
        s.add(FinancialReportSnapshotRecord(**values))
    assert (
        n.client.post(
            n.base + "/native-price-drafts", json={**n.data, "report_id": str(new)}
        ).status_code
        == 422
    )


def test_native_copy_requires_dce_read_right_as_well_as_financial_rights(native, session_factory):
    from app.platform.security.capabilities import Capability

    n = native
    assert n.client.post(n.base + "/native-price-drafts", json=n.data).status_code == 201
    actor = replace(n.actor, capabilities=n.actor.capabilities - {Capability.CASE_DCE_READ.value})
    client = client_for(session_factory, actor, native_storage=n.storage)
    assert client.get(n.base + "/native-price-templates").status_code == 403
    assert (
        client.get(n.base + "/native-price-drafts/" + n.data["command_id"] + "/file").status_code
        == 403
    )


def test_corrupt_historical_native_review_is_rejected_not_presented_as_stale(
    native, session_factory
):
    n = native
    assert n.client.post(n.base + "/native-price-drafts", json=n.data).status_code == 201
    bad = uuid4()
    with session_factory.begin() as s:
        row = dict(
            s.execute(
                sa.select(artifacts).where(
                    artifacts.c.tenant_id == n.actor.tenant_id,
                    artifacts.c.id == UUID(n.data["command_id"]),
                )
            )
            .mappings()
            .one()
        )
        row.update(id=bad, version=2, review_json={})
        s.execute(artifacts.insert().values(**row))
        case = s.get(CaseRecord, n.case)
        case.scope_fingerprint = "a" * 64
        case.aggregate_revision += 1
    assert n.client.get(n.base + "/native-price-drafts/" + str(bad)).status_code == 422
    assert n.client.get(n.base + "/native-price-drafts/" + str(bad) + "/file").status_code == 422

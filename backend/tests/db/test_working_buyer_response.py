"""Working wording can be read and reviewed, but cannot enter C10/P5."""

from dataclasses import replace
from hashlib import sha256
from typing import cast
from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
from app.modules.preparation.application.review_commands import RequestPreparationReviewCommand
from app.modules.preparation.application.working_buyer_commands import (
    CreateWorkingBuyerXlsxCommand,
    RecordWorkingBuyerReviewCommand,
    RequestWorkingBuyerReviewCommand,
)
from app.modules.preparation.infrastructure.buyer_xlsx import inspect_template
from app.modules.preparation.infrastructure.models import (
    PreparationPackageRecord,
    TechnicalResponseDraftRecord,
)
from app.modules.preparation.infrastructure.working_buyer_sources import canonical, digest
from app.platform.events.dispatcher import CommandExecutionError
from tests.application.test_preparation_review import (
    NOW,
    _patron,
    _prepare_document,
)
from tests.application.test_preparation_review import (
    services as services,
)
from tests.application.test_working_buyer_xlsx import workbook


@pytest.fixture
def working(services, session_factory, monkeypatch):
    import app.modules.preparation.application.working_buyer_handler as module
    import app.modules.preparation.infrastructure.buyer_docx_sources as sources
    import app.modules.preparation.infrastructure.working_buyer_sources as context_sources

    actor, assignment, case, requirement, package, document = _prepare_document(
        services, session_factory
    )
    from app.modules.membership.infrastructure.records import CaseAssignmentRecord
    from app.platform.security.capabilities import Capability

    with session_factory.begin() as session:
        assignment_row = session.get(CaseAssignmentRecord, assignment)
        assignment_row.scope_actions_json = [
            *assignment_row.scope_actions_json,
            Capability.CASE_DCE_READ.value,
        ]
    scope = actor.assignment_scopes[0]
    actor = replace(
        actor,
        assignment_scopes=(
            replace(
                scope,
                allowed_actions=scope.allowed_actions | {Capability.CASE_DCE_READ.value},
            ),
        ),
    )
    raw = workbook()
    template_id = uuid4()
    context = {
        "dce_version_id": str(uuid4()),
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "documents": [
            {
                "document_id": str(template_id),
                "sha256": sha256(raw).hexdigest(),
                "filename": "CRT.xlsx",
                "media_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "state": "COMPLETED",
            }
        ]
        + [
            {
                "document_id": str(uuid4()),
                "sha256": "a" * 64,
                "filename": f"Non lue {i}.pdf",
                "media_type": "application/pdf",
                "state": "REVIEW_REQUIRED",
            }
            for i in range(7)
        ],
    }
    monkeypatch.setattr(module, "source_context", lambda session, package, **kwargs: context)
    monkeypatch.setattr(
        context_sources, "source_context", lambda session, package, **kwargs: context
    )
    monkeypatch.setattr(module, "load_buyer_template", lambda *a, **kw: raw)
    monkeypatch.setattr(module, "reread_declared_sources", lambda *a, **kw: None)
    monkeypatch.setattr(sources, "load_buyer_template", lambda *a, **kw: raw)
    with session_factory.begin() as session:
        pkg = session.get(PreparationPackageRecord, package)
        pkg.state = "BLOCKED"
        revision = pkg.aggregate_revision
    region = next(r for r in inspect_template(raw) if r.locator.endswith("!D6"))
    command = CreateWorkingBuyerXlsxCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        package_id=package,
        expected_package_revision=revision,
        draft_id=uuid4(),
        expected_source_context_sha256=digest(canonical(context)),
        template=dict(
            document_id=template_id,
            sha256=sha256(raw).hexdigest(),
            dce_version_id=context["dce_version_id"],
        ),
        fields=[
            dict(
                locator=region.locator,
                expected_xml_sha256=region.xml_sha256,
                content="Méthode proposée, à relire",
                missing="Équipe inconnue",
                source_note="CCTP · page 4",
                source_document_id=template_id,
                source_sha256=sha256(raw).hexdigest(),
            )
        ],
    )
    return actor, package, command, context


def test_working_exact_review_history_retry_and_formal_refusal(services, session_factory, working):
    actor, package, command, context = working
    _, service = services
    first = service.execute(actor=actor, command=command, now=NOW)
    replay = service.execute(actor=actor, command=command, now=NOW)
    assert first.result_code == "WORKING_BUYER_RESPONSE_RECORDED" and replay.replayed
    read = service.read_working_buyer(actor=actor, package_id=package, now=NOW)
    assert read["non_releaseable"] and len(read["history"]) == 1
    row = read["history"][0]
    assert len([x for x in read["source_context"]["documents"] if x["state"] != "COMPLETED"]) == 7
    request = RequestWorkingBuyerReviewCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        package_id=package,
        expected_package_revision=read["package_revision"],
        draft_id=command.draft_id,
        version=1,
        expected_revision=1,
        expected_content_sha256=row["content_sha256"],
    )
    service.execute(actor=actor, command=request, now=NOW)
    assert service.execute(actor=actor, command=request, now=NOW).replayed
    read = service.read_working_buyer(actor=_patron(actor), package_id=package, now=NOW)
    decision = RecordWorkingBuyerReviewCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        package_id=package,
        expected_package_revision=read["package_revision"],
        draft_id=command.draft_id,
        version=1,
        expected_revision=2,
        expected_content_sha256=row["content_sha256"],
        review_note="Texte relu ; équipe toujours inconnue.",
    )
    service.execute(actor=_patron(actor), command=decision, now=NOW)
    read = service.read_working_buyer(actor=_patron(actor), package_id=package, now=NOW)
    assert [r["state"] for r in read["history"]] == [
        "DRAFT",
        "REVIEW_REQUESTED",
        "REVIEWED_WITH_NOTES",
    ]
    assert len({r["content_sha256"] for r in read["history"]}) == 1
    with session_factory() as session:
        assert session.get(PreparationPackageRecord, package).state == "BLOCKED"
        assert (
            session.scalar(
                sa.select(sa.func.count())
                .select_from(TechnicalResponseDraftRecord)
                .where(TechnicalResponseDraftRecord.draft_id == command.draft_id)
            )
            == 0
        )
    formal = RequestPreparationReviewCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        review_id=uuid4(),
        package_id=package,
        expected_package_revision=read["package_revision"],
        target_draft_id=command.draft_id,
        target_draft_version=1,
        target_content_sha256=row["content_sha256"],
    )
    with pytest.raises(CommandExecutionError, match="RESPONSE_DRAFT_UNKNOWN"):
        service.execute(actor=actor, command=formal, now=NOW)
    assert len(service.read_working_buyer(actor=actor, package_id=package, now=NOW)["history"]) == 3
    newer = command.model_copy(
        update={
            "command_id": uuid4(),
            "idempotency_key": uuid4(),
            "expected_package_revision": read["package_revision"],
        }
    )
    service.execute(actor=actor, command=newer, now=NOW)
    history = service.read_working_buyer(actor=actor, package_id=package, now=NOW)["history"]
    assert (
        history[-1]["version"],
        history[-1]["revision"],
        history[-1]["state"],
        history[-1]["review_note"],
    ) == (2, 1, "DRAFT", None)
    from app.platform.persistence.models import DomainEventRecord

    with session_factory() as session:
        events = session.scalars(
            sa.select(DomainEventRecord).where(
                DomainEventRecord.tenant_id == actor.tenant_id,
                DomainEventRecord.event_type == "WorkingBuyerResponseRecorded",
            )
        ).all()
        assert sorted(e.aggregate_revision for e in events) == [1, 2, 3, 4]


def test_working_stale_context_wrong_role_and_tenant_are_refused(
    services, session_factory, working
):
    actor, package, command, context = working
    _, service = services
    from app.platform.security.capabilities import Capability

    scope = actor.assignment_scopes[0]
    without_dce = replace(
        actor,
        assignment_scopes=(
            replace(
                scope, allowed_actions=scope.allowed_actions - {Capability.CASE_DCE_READ.value}
            ),
        ),
    )
    with pytest.raises(PermissionError):
        service.read_working_buyer(actor=without_dce, package_id=package, now=NOW)
    with pytest.raises(PermissionError):
        service.execute(actor=replace(actor, mfa_verified_at=None), command=command, now=NOW)
    with pytest.raises(PermissionError):
        service.execute(actor=_patron(actor), command=command, now=NOW)
    with pytest.raises(PermissionError):
        service.execute(actor=replace(actor, tenant_id=uuid4()), command=command, now=NOW)
    service.execute(actor=actor, command=command, now=NOW)
    read = service.read_working_buyer(actor=actor, package_id=package, now=NOW)
    row = read["history"][0]
    context["documents"][1]["sha256"] = "b" * 64
    changed = service.read_working_buyer(actor=actor, package_id=package, now=NOW)
    assert changed["history"][0]["context_state"] == "STALE"
    request = RequestWorkingBuyerReviewCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        package_id=package,
        expected_package_revision=read["package_revision"],
        draft_id=command.draft_id,
        version=1,
        expected_revision=1,
        expected_content_sha256=row["content_sha256"],
    )
    with pytest.raises(CommandExecutionError, match="WORKING_BUYER_SOURCES_CHANGED"):
        service.execute(actor=actor, command=request, now=NOW)
    with pytest.raises(PermissionError):
        service.read_working_buyer(
            actor=replace(actor, tenant_id=uuid4()), package_id=package, now=NOW
        )


def test_working_history_is_append_only_and_downgrade_refuses_loss(
    services, session_factory, working
):
    from alembic import command as alembic_command
    from alembic.config import Config
    from tests.support.database import ALEMBIC_INI, DATABASE_URL

    actor, package, command, context = working
    services[1].execute(actor=actor, command=command, now=NOW)
    for statement in [
        "UPDATE working_buyer_response_revisions SET state='REVIEWED_WITH_NOTES' WHERE id=:id",
        "DELETE FROM working_buyer_response_revisions WHERE id=:id",
    ]:
        with (
            pytest.raises(sa.exc.DBAPIError, match="append-only"),
            session_factory.begin() as session,
        ):
            session.execute(sa.text(statement), {"id": command.command_id})
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    with pytest.raises(RuntimeError, match="WORKING_BUYER_HISTORY_LOSS_REFUSED"):
        alembic_command.downgrade(config, "20261123_0152")
    with session_factory() as session:
        assert session.scalar(sa.text("SELECT version_num FROM alembic_version")) == "20261129_0154"
        assert (
            session.scalar(
                sa.text("SELECT count(*) FROM working_buyer_response_revisions WHERE id=:id"),
                {"id": command.command_id},
            )
            == 1
        )


def test_real_source_context_adapter_executes_without_a_mocked_classification_model(
    services, session_factory
):
    from app.modules.preparation.infrastructure.working_buyer_sources import source_context

    actor, assignment, case, requirement, package_id, document = _prepare_document(
        services, session_factory
    )
    with session_factory() as session:
        package = session.get(PreparationPackageRecord, package_id)
        context = source_context(session, package, require_current=False)
        assert context["dce_version_id"] == str(package.dce_version_id)
        assert isinstance(context["documents"], list)
        assert context["coverage"] == "UNKNOWN"
        assert context["gate_effect"] == "NONE"
        assert "classifications" in context
        assert all(
            {"document_id", "sha256", "state", "filename"} <= d.keys() for d in context["documents"]
        )


def test_working_creation_http_response_and_replay_after_commit(services, session_factory, working):
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from app.interfaces.http.routes.preparation import build_preparation_review_router
    from app.modules.membership.infrastructure.records import CaseAssignmentRecord
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    actor, package, command, context = working
    current = datetime.now(UTC)
    actor = replace(actor, mfa_verified_at=current)
    with session_factory.begin() as session:
        pkg = session.get(PreparationPackageRecord, package)
        assignment = session.get(CaseAssignmentRecord, pkg.assignment_id)
        assignment.ends_at = None
    app = FastAPI()
    app.include_router(
        build_preparation_review_router(
            service=services[1],
            security_runtime=cast(
                ConsultationSecurityRuntime,
                SimpleNamespace(context_resolver=SimpleNamespace(resolve=lambda **kwargs: actor)),
            ),
        )
    )
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            f"/api/v1/preparation/{package}/working-buyer-responses",
            json=command.model_dump(mode="json"),
            headers={"Authorization": "Bearer synthetic-test-token"},
        )
        assert response.status_code == 201, response.text
        assert response.json()["status"] == "SUCCEEDED"
        assert response.json()["result_code"] == "WORKING_BUYER_RESPONSE_RECORDED"
        replay = client.post(
            f"/api/v1/preparation/{package}/working-buyer-responses",
            json=command.model_dump(mode="json"),
            headers={"Authorization": "Bearer synthetic-test-token"},
        )
        assert replay.status_code == 200 and replay.json()["replayed"]
        records = client.get(
            f"/api/v1/preparation/{package}/working-buyer-responses",
            headers={"Authorization": "Bearer synthetic-test-token"},
        )
        assert records.status_code == 200 and len(records.json()["history"]) == 1

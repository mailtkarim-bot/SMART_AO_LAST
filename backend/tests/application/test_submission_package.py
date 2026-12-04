from __future__ import annotations

import hashlib
import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.decision.domain.submission_gate import DecisionSubmissionGateSnapshot
from app.modules.preparation.application.commands import GenerateTechnicalDocumentCommand
from app.modules.preparation.application.service import PreparationService, preparation_handlers
from app.modules.preparation.infrastructure.dce_preparation_reader import (
    SqlAlchemyPreparationDceReader,
)
from app.modules.preparation.infrastructure.document_storage import LocalGeneratedDocumentStorage
from app.modules.preparation.infrastructure.models import PreparationPackageRecord
from app.modules.submission.application.commands import (
    AuthorizeSubmissionPackageCommand,
    PrepareSubmissionPackageCommand,
)
from app.modules.submission.application.ports import SubmissionDecisionGateReader
from app.modules.submission.application.service import (
    AuthorizeSubmissionPackageHandler,
    PrepareSubmissionPackageHandler,
    SubmissionPackageService,
    submission_handlers,
)
from app.platform.events.dispatcher import (
    CommandContext,
    CommandDispatcher,
    CommandExecutionError,
)
from app.platform.persistence.models import DomainEventRecord, OutboxMessageRecord
from app.platform.security.authorization import AuthorizationPolicy
from app.platform.security.capabilities import capabilities_for
from app.platform.security.context import ActorContext, ActorKind, MembershipState
from app.platform.security.models import (
    FinancialReportSnapshotRecord,
    SecurityAuditEventRecord,
    SubmissionPackageAuthorizationRecord,
    SubmissionPackageRecord,
)
from sqlalchemy.orm import Session, sessionmaker

from tests.application.test_collab_work_task import NOW, _seed
from tests.application.test_preparation_completeness import (
    _confirm_requirement,
    _dce_version_id,
    _enable_preparation_scope,
    _readiness_command,
    _seed_capability_assessment,
)

pytest_plugins = ("tests.application.test_collab_work_task",)


class _ReadySubmissionDecisionGateReader:
    def read(self, *, session, tenant_id, case_id):
        return DecisionSubmissionGateSnapshot(
            lifecycle="FINALIZED",
            outcome="GO",
            context_status="FROZEN",
            condition_status="NOT_APPLICABLE",
            open_condition_count=0,
            unresolved_risk_action_count=0,
            all_dce_requirements_confirmed=True,
        )


@pytest.fixture
def services(session_factory: sessionmaker[Session], tmp_path):
    storage = LocalGeneratedDocumentStorage(root=tmp_path / "generated")
    decision_gate_reader: SubmissionDecisionGateReader = _ReadySubmissionDecisionGateReader()
    dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            **preparation_handlers(
                storage=storage,
                dce_reader=SqlAlchemyPreparationDceReader(),
            ),
            **submission_handlers(decision_gate_reader=decision_gate_reader),
        },
    )
    policy = AuthorizationPolicy()
    preparation = PreparationService(
        session_factory=session_factory,
        dispatcher=dispatcher,
        policy=policy,
        storage=storage,
    )
    submission = SubmissionPackageService(
        session_factory=session_factory,
        dispatcher=dispatcher,
        policy=policy,
        storage=storage,
        decision_gate_reader=decision_gate_reader,
    )
    return preparation, submission


def _prepare_generated_document(services, session_factory, template_setup=None):
    preparation, _ = services
    actor, assignment_id, case_id, requirement_id = _seed(session_factory)
    actor = _enable_preparation_scope(session_factory, actor, assignment_id)
    dce_version_id = _dce_version_id(session_factory, actor.tenant_id)
    if template_setup is not None:
        template_setup(actor, case_id, dce_version_id)
    package_id = uuid4()
    preparation.execute(
        actor=actor,
        command=_readiness_command(
            actor=actor,
            assignment_id=assignment_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            package_id=package_id,
            expected_revision=0,
        ),
        now=NOW,
    )
    _confirm_requirement(session_factory, actor=actor, requirement_id=requirement_id)
    preparation.execute(
        actor=actor,
        command=_readiness_command(
            actor=actor,
            assignment_id=assignment_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            package_id=package_id,
            expected_revision=1,
        ),
        now=NOW,
    )
    document_id = uuid4()
    preparation.execute(
        actor=actor,
        command=GenerateTechnicalDocumentCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            package_id=package_id,
            document_id=document_id,
            expected_revision=2,
            readiness_revision=2,
            document_kind="TECHNICAL_RESPONSE",
        ),
        now=NOW,
    )
    patron = replace(
        actor,
        actor_kind=ActorKind.PATRON_ADMIN,
        capabilities=capabilities_for(ActorKind.PATRON_ADMIN),
    )
    return patron, package_id, case_id


def _publish_snapshot(session_factory, *, tenant_id, case_id) -> UUID:
    snapshot_id = uuid4()
    with session_factory.begin() as session:
        session.add(
            FinancialReportSnapshotRecord(
                id=snapshot_id,
                tenant_id=tenant_id,
                case_id=case_id,
                state="PUBLISHED",
                currency_code="EUR",
                ruleset_version=1,
                aggregate_revision=4,
                calculated_at=NOW,
                published_at=NOW,
                sales_total_minor=100_000,
                direct_cost_total_minor=40_000,
                overhead_total_minor=10_000,
                subcontracting_total_minor=0,
                contingency_total_minor=5_000,
                gross_margin_minor=45_000,
                gross_margin_rate_bps=4500,
                forecast_cashflow_minor=45_000,
            )
        )
    return snapshot_id


def _authorize_package(submission, actor, package_id: UUID, *, version: int = 1):
    return submission.authorize(
        actor=actor,
        command=AuthorizeSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            authorization_id=uuid4(),
            submission_package_id=package_id,
            expected_package_version=version,
            rationale="Paquet contrôlé et autorisé pour la remise humaine.",
        ),
        now=NOW,
    )


@pytest.mark.db
@pytest.mark.security
def test_submission_package_is_hashed_idempotent_and_append_only(services, session_factory) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    snapshot_id = _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=preparation_package_id,
        expected_preparation_revision=3,
    )

    prepared = submission.prepare(actor=actor, command=command, now=NOW)
    replay = submission.prepare(actor=actor, command=command, now=NOW)

    assert prepared.result_code == "SUBMISSION_PACKAGE_PREPARED"
    assert replay.replayed is True
    package_id = prepared.aggregate_refs[0]["aggregate_id"]
    authorized = _authorize_package(submission, actor, UUID(package_id))
    assert authorized.result_code == "SUBMISSION_PACKAGE_AUTHORIZED"
    archive = submission.export(actor=actor, submission_package_id=UUID(package_id), now=NOW)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        names = sorted(bundle.namelist())
        exported_manifest = json.loads(bundle.read("manifest.json"))
        technical_content = bundle.read("technical-response.md")
    assert names == ["manifest.json", "technical-response.md"]
    assert exported_manifest["schema_version"] == 2
    assert exported_manifest["exclusions"] == [
        "private_storage",
        "financial_amounts",
        "external_submission_result",
    ]
    assert "storage_key" not in str(exported_manifest)
    assert "sales_total_minor" not in str(exported_manifest)
    assert technical_content.startswith("# Réponse technique".encode())
    with session_factory() as session:
        record = session.get(SubmissionPackageRecord, package_id)
        assert record is not None
        assert record.state == "PRET_CONTROLE"
        assert record.financial_snapshot_id == snapshot_id
        assert record.manifest_json["external_submission"] == "NOT_PERFORMED"
        case = session.get(CaseRecord, case_id)
        assert case is not None
        assert record.manifest_json["scope"] == case.scope_json
        authorization = session.scalar(
            sa.select(SubmissionPackageAuthorizationRecord).where(
                SubmissionPackageAuthorizationRecord.submission_package_id == record.id
            )
        )
        assert authorization is not None
        assert authorization.package_version == record.version
        assert authorization.manifest_sha256 == record.manifest_sha256
        assert "sales_total_minor" not in str(record.manifest_json)
        assert (
            session.scalar(
                sa.select(sa.func.count()).where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.preparation_package_id == preparation_package_id,
                )
            )
            == 1
        )
        assert (
            session.scalar(
                sa.select(sa.func.count()).where(
                    DomainEventRecord.tenant_id == actor.tenant_id,
                    DomainEventRecord.aggregate_id == record.id,
                )
            )
            == 2
        )
        assert (
            session.scalar(
                sa.select(sa.func.count()).where(OutboxMessageRecord.tenant_id == actor.tenant_id)
            )
            >= 2
        )
        audit = session.scalar(
            sa.select(SecurityAuditEventRecord).where(
                SecurityAuditEventRecord.tenant_id == actor.tenant_id,
                SecurityAuditEventRecord.action == "submission.export",
            )
        )
        notification = session.scalar(
            sa.select(OutboxMessageRecord).where(
                OutboxMessageRecord.tenant_id == actor.tenant_id,
                OutboxMessageRecord.topic == "submission.package.exported",
            )
        )
        assert audit is not None
        assert audit.event_type == "SUBMISSION_PACKAGE_EXPORTED"
        assert audit.metadata_json == {"channel": "download"}
        assert notification is not None
        assert notification.payload_json["archive_sha256"]
        smtp_notification = session.scalar(
            sa.select(OutboxMessageRecord).where(
                OutboxMessageRecord.tenant_id == actor.tenant_id,
                OutboxMessageRecord.topic == "submission.package.exported.smtp",
            )
        )
        assert smtp_notification is not None
        assert smtp_notification.event_id == notification.event_id
        assert smtp_notification.payload_json == {
            "submission_package_id": str(record.id),
            "delivery": "EXPORT_READY",
        }
        assert "archive_sha256" not in smtp_notification.payload_json
        assert "financial_snapshot_id" not in smtp_notification.payload_json

    with pytest.raises(sa.exc.ProgrammingError), session_factory.begin() as session:
        session.execute(
            sa.update(SubmissionPackageRecord)
            .where(SubmissionPackageRecord.tenant_id == actor.tenant_id)
            .values(state="AUTORISE_DEPOT")
        )


@pytest.mark.db
@pytest.mark.security
def test_candidature_only_package_requires_reason_and_omits_pricing(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=preparation_package_id,
        expected_preparation_revision=3,
        submission_mode="CANDIDATURE_ONLY",
        candidature_only_reason="Le dossier porte uniquement sur la phase de candidature.",
    )
    with pytest.raises(CommandExecutionError, match="CANDIDATURE_ONLY_REASON_REQUIRED"):
        submission.prepare(
            actor=actor,
            command=command.model_copy(update={"candidature_only_reason": None}),
            now=NOW,
        )
    prepared = submission.prepare(actor=actor, command=command, now=NOW)

    with session_factory() as session:
        record = session.get(SubmissionPackageRecord, prepared.aggregate_refs[0]["aggregate_id"])
        assert record is not None
        assert record.financial_snapshot_id is None
        assert record.manifest_json["submission_mode"] == "CANDIDATURE_ONLY"
        assert record.manifest_json["candidature_only_reason"]
        assert not any(
            entry.get("kind") == "OFFICIAL_PRICING_VERSION"
            for entry in record.manifest_json["entries"]
        )


@pytest.mark.db
@pytest.mark.security
def test_redeposit_prepares_new_version_and_requires_new_authorization(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    first_command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=preparation_package_id,
        expected_preparation_revision=3,
    )
    first = submission.prepare(actor=actor, command=first_command, now=NOW)
    second = submission.prepare(
        actor=actor,
        command=first_command.model_copy(
            update={"command_id": uuid4(), "idempotency_key": uuid4()}
        ),
        now=NOW,
    )

    first_id = UUID(first.aggregate_refs[0]["aggregate_id"])
    second_id = UUID(second.aggregate_refs[0]["aggregate_id"])
    assert first_id != second_id
    with session_factory() as session:
        versions = session.scalars(
            sa.select(SubmissionPackageRecord.version)
            .where(SubmissionPackageRecord.preparation_package_id == preparation_package_id)
            .order_by(SubmissionPackageRecord.version)
        ).all()
    assert versions == [1, 2]

    with pytest.raises(CommandExecutionError, match="SUBMISSION_PACKAGE_NOT_AUTHORIZED"):
        submission.export(actor=actor, submission_package_id=second_id, now=NOW)
    authorized = _authorize_package(submission, actor, second_id, version=2)
    assert authorized.result_code == "SUBMISSION_PACKAGE_AUTHORIZED"
    archive = submission.export(actor=actor, submission_package_id=second_id, now=NOW)
    assert archive[:2] == b"PK"


@pytest.mark.db
@pytest.mark.security
def test_submission_export_rejects_missing_unauthorized_unconfigured_and_corrupt_inputs(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        submission.export(actor=actor, submission_package_id=uuid4(), now=NOW)

    collaborator = replace(actor, actor_kind=ActorKind.COLLABORATEUR)
    with pytest.raises(PermissionError, match="SUBMISSION_PATRON_REQUIRED"):
        submission.export(actor=collaborator, submission_package_id=uuid4(), now=NOW)

    unconfigured = SubmissionPackageService(
        session_factory=session_factory,
        dispatcher=submission._dispatcher,  # noqa: SLF001
        policy=AuthorizationPolicy(),
    )
    with pytest.raises(RuntimeError, match="SUBMISSION_EXPORT_STORAGE_NOT_CONFIGURED"):
        unconfigured.export(actor=actor, submission_package_id=uuid4(), now=NOW)

    prepared = submission.prepare(
        actor=actor,
        command=PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            preparation_package_id=preparation_package_id,
            expected_preparation_revision=3,
        ),
        now=NOW,
    )
    package_id = prepared.aggregate_refs[0]["aggregate_id"]
    with pytest.raises(sa.exc.ProgrammingError), session_factory.begin() as session:
        session.execute(
            sa.update(SubmissionPackageRecord)
            .where(SubmissionPackageRecord.id == package_id)
            .values(manifest_json={"schema_version": 999})
        )


@pytest.mark.db
@pytest.mark.security
def test_submission_manifest_preview_is_bounded_and_reflects_p5_status(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    prepared = submission.prepare(
        actor=actor,
        command=PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            preparation_package_id=preparation_package_id,
            expected_preparation_revision=3,
        ),
        now=NOW,
    )
    package_id = UUID(prepared.aggregate_refs[0]["aggregate_id"])

    before = submission.read_manifest(actor=actor, submission_package_id=package_id, now=NOW)
    assert before["source_origin_state"] == "UNKNOWN"
    assert before["authorization_status"] == "NOT_AUTHORIZED"
    assert before["external_submission"] == "NOT_PERFORMED"
    assert "storage_key" not in str(before["manifest"])
    assert "sales_total_minor" not in str(before["manifest"])
    assert before["manifest"]["exclusions"] == [
        "private_storage",
        "financial_amounts",
        "external_submission_result",
    ]

    authorized = _authorize_package(submission, actor, package_id)
    assert authorized.result_code == "SUBMISSION_PACKAGE_AUTHORIZED"
    after = submission.read_manifest(actor=actor, submission_package_id=package_id, now=NOW)
    assert after["authorization_status"] == "AUTHORIZED"
    assert after["manifest_sha256"] == before["manifest_sha256"]


def test_submission_manifest_preview_rejects_collaborator() -> None:
    actor = _patron_actor()
    service = SubmissionPackageService(
        session_factory=SimpleNamespace(),
        dispatcher=MagicMock(),
        policy=MagicMock(),
    )

    with pytest.raises(PermissionError, match="SUBMISSION_PATRON_REQUIRED"):
        service.read_manifest(
            actor=replace(actor, actor_kind=ActorKind.COLLABORATEUR),
            submission_package_id=uuid4(),
            now=NOW,
        )


@pytest.mark.concurrency
@pytest.mark.db
@pytest.mark.security
def test_concurrent_submission_manifest_assembly_serializes_versions_without_duplicates(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    commands = [
        PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            preparation_package_id=preparation_package_id,
            expected_preparation_revision=3,
        )
        for _ in range(6)
    ]

    def assemble(command: PrepareSubmissionPackageCommand):
        return submission.prepare(actor=actor, command=command, now=NOW)

    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(assemble, commands))

    assert all(result.result_code == "SUBMISSION_PACKAGE_PREPARED" for result in results)
    with session_factory() as session:
        records = list(
            session.scalars(
                sa.select(SubmissionPackageRecord)
                .where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.preparation_package_id == preparation_package_id,
                )
                .order_by(SubmissionPackageRecord.version)
            )
        )
    assert [record.version for record in records] == list(range(1, 7))
    assert len({record.manifest_sha256 for record in records}) == 1
    assert all(record.manifest_json["schema_version"] == 2 for record in records)


@pytest.mark.db
@pytest.mark.security
def test_submission_manifest_freezes_validated_enterprise_capability_proofs(
    services, session_factory
) -> None:
    preparation, submission = services
    actor, assignment_id, case_id, _, _ = _seed_capability_assessment(
        session_factory,
        proof_status="VALIDATED",
        proof_expires_at=NOW.replace(year=2027),
    )
    dce_version_id = _dce_version_id(session_factory, actor.tenant_id)
    preparation_package_id = uuid4()
    preparation.execute(
        actor=actor,
        command=_readiness_command(
            actor=actor,
            assignment_id=assignment_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            package_id=preparation_package_id,
            expected_revision=0,
        ),
        now=NOW,
    )
    preparation.execute(
        actor=actor,
        command=GenerateTechnicalDocumentCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            package_id=preparation_package_id,
            document_id=uuid4(),
            expected_revision=1,
            readiness_revision=1,
            document_kind="TECHNICAL_RESPONSE",
        ),
        now=NOW,
    )
    patron = replace(
        actor,
        actor_kind=ActorKind.PATRON_ADMIN,
        capabilities=capabilities_for(ActorKind.PATRON_ADMIN),
    )
    snapshot_id = _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    result = submission.prepare(
        actor=patron,
        command=PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            correlation_id=uuid4(),
            preparation_package_id=preparation_package_id,
            expected_preparation_revision=2,
        ),
        now=NOW,
    )
    with session_factory() as session:
        record = session.get(SubmissionPackageRecord, result.aggregate_refs[0]["aggregate_id"])
    assert record is not None
    assert record.financial_snapshot_id == snapshot_id
    enterprise_entries = [
        entry
        for entry in record.manifest_json["entries"]
        if entry["kind"] == "ENTERPRISE_CAPABILITY"
    ]
    assert len(enterprise_entries) == 1
    assert enterprise_entries[0]["proof_documents"][0]["document_kind"] == "INSURANCE"
    assert "storage_key" not in str(record.manifest_json)
    assert "sales_total_minor" not in str(record.manifest_json)


@pytest.mark.db
@pytest.mark.security
def test_submission_package_requires_published_snapshot_and_current_revision(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_package_id, case_id = _prepare_generated_document(services, session_factory)
    command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=preparation_package_id,
        expected_preparation_revision=3,
    )
    with pytest.raises(CommandExecutionError, match="OFFICIAL_PRICE_NOT_PUBLISHED"):
        submission.prepare(actor=actor, command=command, now=NOW)

    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    with pytest.raises(CommandExecutionError, match="VERSION_CONFLICT"):
        submission.prepare(
            actor=actor,
            command=command.model_copy(update={"expected_preparation_revision": 2}),
            now=NOW,
        )


class _ScalarSequence:
    def __init__(self, values: list[object]) -> None:
        self._values = iter(values)

    def next(self) -> object:
        return next(self._values)


class _EnterpriseBranchSession:
    def __init__(self, *, scalar_values: list[object], scalars_values: list[list[object]]) -> None:
        self._scalar_values = _ScalarSequence(scalar_values)
        self._scalars_values = _ScalarSequence(
            [SimpleNamespace(all=lambda values=values: values) for values in scalars_values]
        )

    def scalar(self, *_args, **_kwargs) -> object:
        return self._scalar_values.next()

    def scalars(self, *_args, **_kwargs) -> object:
        return self._scalars_values.next()


def _enterprise_branch_inputs() -> tuple[SimpleNamespace, CommandContext, SimpleNamespace]:
    proposal = SimpleNamespace(
        validity_state="CURRENT",
        capability_id=uuid4(),
        capability_version_id=uuid4(),
    )
    preparation = SimpleNamespace(case_id=uuid4(), assignment_id=uuid4())
    context = CommandContext(
        tenant_id=uuid4(),
        actor_id=uuid4(),
        actor_kind=ActorKind.PATRON_ADMIN.value,
        received_at=NOW,
        membership_id=uuid4(),
    )
    return proposal, context, preparation


def _active_capability_version(
    proposal: SimpleNamespace,
) -> tuple[SimpleNamespace, SimpleNamespace]:
    capability = SimpleNamespace(
        id=proposal.capability_id,
        company_id=uuid4(),
        state="ACTIVE",
        capability_kind="PLUMBER",
        name="Qualification",
        summary="Qualification BTP",
    )
    version = SimpleNamespace(
        id=proposal.capability_version_id,
        capability_id=proposal.capability_id,
        valid_from=NOW - timedelta(days=1),
        valid_until=NOW + timedelta(days=30),
        version_number=1,
        title="Version 1",
        description="Description",
        usage_scope="France",
    )
    return capability, version


def test_submission_manifest_rejects_expired_capability_proposal() -> None:
    proposal, context, preparation = _enterprise_branch_inputs()
    proposal.validity_state = "EXPIRED"
    session = _EnterpriseBranchSession(scalar_values=[], scalars_values=[[proposal]])

    with pytest.raises(CommandExecutionError, match="CAPABILITY_PROOF_EXPIRED"):
        PrepareSubmissionPackageHandler()._validated_enterprise_entries(  # noqa: SLF001
            session=session,
            preparation=cast(PreparationPackageRecord, preparation),
            context=context,
        )


@pytest.mark.parametrize("capability_state", ["INACTIVE", "MISSING"])
def test_submission_manifest_rejects_unauthorized_capability(capability_state: str) -> None:
    proposal, context, preparation = _enterprise_branch_inputs()
    capability, version = _active_capability_version(proposal)
    capability_or_none: SimpleNamespace | None = (
        None
        if capability_state == "MISSING"
        else SimpleNamespace(**{**vars(capability), "state": "INACTIVE"})
    )
    session = _EnterpriseBranchSession(
        scalar_values=[capability_or_none, version], scalars_values=[[proposal]]
    )

    with pytest.raises(CommandExecutionError, match="CAPABILITY_PROOF_UNAUTHORIZED"):
        PrepareSubmissionPackageHandler()._validated_enterprise_entries(  # noqa: SLF001
            session=session,
            preparation=cast(PreparationPackageRecord, preparation),
            context=context,
        )


def test_submission_manifest_rejects_version_outside_validity_window() -> None:
    proposal, context, preparation = _enterprise_branch_inputs()
    capability, version = _active_capability_version(proposal)
    version.valid_from = NOW + timedelta(days=1)
    session = _EnterpriseBranchSession(
        scalar_values=[capability, version], scalars_values=[[proposal]]
    )

    with pytest.raises(CommandExecutionError, match="CAPABILITY_PROOF_EXPIRED"):
        PrepareSubmissionPackageHandler()._validated_enterprise_entries(  # noqa: SLF001
            session=session,
            preparation=cast(PreparationPackageRecord, preparation),
            context=context,
        )


def test_submission_manifest_rejects_missing_proof_link() -> None:
    proposal, context, preparation = _enterprise_branch_inputs()
    capability, version = _active_capability_version(proposal)
    session = _EnterpriseBranchSession(
        scalar_values=[capability, version], scalars_values=[[proposal], []]
    )

    with pytest.raises(CommandExecutionError, match="CAPABILITY_PROOF_MISSING"):
        PrepareSubmissionPackageHandler()._validated_enterprise_entries(  # noqa: SLF001
            session=session,
            preparation=cast(PreparationPackageRecord, preparation),
            context=context,
        )


@pytest.mark.parametrize(
    ("company_matches", "verification_status", "expired"),
    [(False, "VALIDATED", False), (True, "PENDING", False), (True, "VALIDATED", True)],
)
def test_submission_manifest_rejects_invalid_proof_document(
    company_matches: bool, verification_status: str, expired: bool
) -> None:
    proposal, context, preparation = _enterprise_branch_inputs()
    capability, version = _active_capability_version(proposal)
    link = SimpleNamespace(document_id=uuid4())
    document = SimpleNamespace(
        id=link.document_id,
        company_id=capability.company_id if company_matches else uuid4(),
        verification_status=verification_status,
        expires_at=NOW - timedelta(days=1) if expired else NOW + timedelta(days=1),
    )
    session = _EnterpriseBranchSession(
        scalar_values=[capability, version, document, verification_status],
        scalars_values=[[proposal], [link]],
    )
    expected = "CAPABILITY_PROOF_EXPIRED" if expired else "CAPABILITY_PROOF_UNAUTHORIZED"

    with pytest.raises(CommandExecutionError, match=expected):
        PrepareSubmissionPackageHandler()._validated_enterprise_entries(  # noqa: SLF001
            session=session,
            preparation=cast(PreparationPackageRecord, preparation),
            context=context,
        )


class _AllowPolicy:
    def __init__(self, allowed: bool, code: str = "DENIED") -> None:
        self._allowed = allowed
        self._code = code

    def authorize(self, **_kwargs):
        return SimpleNamespace(allowed=self._allowed, code=self._code)


def _patron_actor() -> ActorContext:
    return ActorContext(
        actor_kind=ActorKind.PATRON_ADMIN,
        membership_id=uuid4(),
        tenant_id=uuid4(),
        actor_id=uuid4(),
        identity_id=uuid4(),
        session_id=uuid4(),
        membership_state=MembershipState.ACTIVE,
        capabilities=capabilities_for(ActorKind.PATRON_ADMIN),
        assigned_case_ids=frozenset(),
        authenticated_at=NOW,
        mfa_verified_at=NOW,
        correlation_id=uuid4(),
    )


def _prepare_submission_command(
    *, package_id: UUID | None = None, expected_revision: int = 2
) -> PrepareSubmissionPackageCommand:
    return PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=package_id or uuid4(),
        expected_preparation_revision=expected_revision,
    )


def _service_with_session(values: list[object], *, policy: object) -> SubmissionPackageService:
    from unittest.mock import MagicMock

    session = MagicMock()
    session.scalar.side_effect = values
    factory = MagicMock()
    factory.return_value.__enter__.return_value = session
    factory.begin.return_value.__enter__.return_value = session
    storage = SimpleNamespace(read=lambda **_kwargs: b"technical")
    return SubmissionPackageService(
        session_factory=factory,
        dispatcher=MagicMock(),
        policy=cast(AuthorizationPolicy, policy),
        storage=storage,
    )


def test_submission_export_rejects_unauthorized_policy() -> None:
    actor = _patron_actor()
    service = _service_with_session([], policy=_AllowPolicy(False, "DENIED"))

    with pytest.raises(PermissionError, match="DENIED"):
        service.export(actor=actor, submission_package_id=uuid4(), now=NOW)


def test_submission_export_requires_patron_step_up() -> None:
    policy = MagicMock()
    policy.authorize.return_value = SimpleNamespace(allowed=False, code="STEP_UP_REQUIRED")
    service = _service_with_session([], policy=policy)

    with pytest.raises(PermissionError, match="STEP_UP_REQUIRED"):
        service.export(actor=_patron_actor(), submission_package_id=uuid4(), now=NOW)

    assert policy.authorize.call_args.kwargs["request"].mfa_required is True


def test_submission_export_rejects_corrupt_manifest() -> None:
    import hashlib

    actor = _patron_actor()
    manifest = {"schema_version": 2}
    manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    record = SimpleNamespace(
        tenant_id=actor.tenant_id,
        id=uuid4(),
        manifest_json=manifest,
        manifest_sha256=hashlib.sha256(b"wrong").hexdigest(),
    )
    service = _service_with_session([record], policy=_AllowPolicy(True))

    with pytest.raises(CommandExecutionError, match="SUBMISSION_MANIFEST_INTEGRITY_FAILED"):
        service.export(actor=actor, submission_package_id=record.id, now=NOW)

    assert manifest_bytes != b"wrong"


def test_submission_export_requires_technical_document() -> None:
    import hashlib

    actor = _patron_actor()
    manifest = {"schema_version": 2}
    manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    record = SimpleNamespace(
        tenant_id=actor.tenant_id,
        id=uuid4(),
        manifest_json=manifest,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        technical_document_id=uuid4(),
    )
    service = _service_with_session([record, None], policy=_AllowPolicy(True))

    with pytest.raises(CommandExecutionError, match="TECHNICAL_DOCUMENT_REQUIRED"):
        service.export(actor=actor, submission_package_id=record.id, now=NOW)


def test_submission_prepare_rejects_actor_and_policy() -> None:
    service = SubmissionPackageService(
        session_factory=SimpleNamespace(),
        dispatcher=cast(CommandDispatcher, SimpleNamespace(dispatch=lambda **_kwargs: None)),
        policy=_AllowPolicy(True),
    )
    collaborator = replace(_patron_actor(), actor_kind=ActorKind.COLLABORATEUR)
    command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        preparation_package_id=uuid4(),
        expected_preparation_revision=1,
    )
    with pytest.raises(PermissionError, match="SUBMISSION_PATRON_REQUIRED"):
        service.prepare(actor=collaborator, command=command, now=NOW)

    with pytest.raises(PermissionError, match="DENIED"):
        SubmissionPackageService(
            session_factory=SimpleNamespace(),
            dispatcher=cast(CommandDispatcher, SimpleNamespace(dispatch=lambda **_kwargs: None)),
            policy=_AllowPolicy(False, "DENIED"),
        ).prepare(actor=_patron_actor(), command=command, now=NOW)


def test_submission_authorize_requires_patron_step_up_and_dispatches() -> None:
    policy = MagicMock()
    policy.authorize.return_value = SimpleNamespace(allowed=True, code="ALLOWED")
    dispatcher = MagicMock()
    dispatcher.dispatch.return_value = SimpleNamespace(result_code="ok")
    service = SubmissionPackageService(
        session_factory=SimpleNamespace(),
        dispatcher=dispatcher,
        policy=policy,
    )
    actor = _patron_actor()
    command = AuthorizeSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        authorization_id=uuid4(),
        submission_package_id=uuid4(),
        expected_package_version=1,
        rationale="Paquet relu.",
    )

    result = service.authorize(actor=actor, command=command, now=NOW)

    assert result.result_code == "ok"
    assert dispatcher.dispatch.call_args.kwargs["context"].actor_id == actor.actor_id
    assert policy.authorize.call_args.kwargs["request"].mfa_required is True


def test_submission_authorize_rejects_collaborator() -> None:
    service = SubmissionPackageService(
        session_factory=SimpleNamespace(),
        dispatcher=MagicMock(),
        policy=MagicMock(),
    )
    command = AuthorizeSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        authorization_id=uuid4(),
        submission_package_id=uuid4(),
        expected_package_version=1,
        rationale="Paquet relu.",
    )

    with pytest.raises(PermissionError, match="SUBMISSION_PATRON_REQUIRED"):
        service.authorize(
            actor=replace(_patron_actor(), actor_kind=ActorKind.COLLABORATEUR),
            command=command,
            now=NOW,
        )


def _handler_context(actor_kind: str = ActorKind.PATRON_ADMIN.value) -> CommandContext:
    return CommandContext(
        tenant_id=uuid4(),
        actor_id=uuid4(),
        actor_kind=actor_kind,
        received_at=NOW,
        membership_id=uuid4(),
    )


def _handler_session(values: list[object]) -> SimpleNamespace:
    iterator = iter(values)
    return SimpleNamespace(scalar=lambda *_args, **_kwargs: next(iterator))


def test_authorize_handler_appends_exact_manifest_authorization() -> None:
    manifest = {"schema_version": 2, "external_submission": "NOT_PERFORMED"}
    manifest_sha256 = hashlib.sha256(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    package = SimpleNamespace(
        id=uuid4(),
        case_id=uuid4(),
        version=3,
        state="PRET_CONTROLE",
        manifest_json=manifest,
        manifest_sha256=manifest_sha256,
    )
    captured: list[object] = []

    class _Session:
        def __init__(self):
            self.values = iter([package, None])

        def scalar(self, *_args, **_kwargs):
            return next(self.values)

        def add(self, value):
            captured.append(value)

    command = AuthorizeSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        authorization_id=uuid4(),
        submission_package_id=package.id,
        expected_package_version=3,
        rationale="Revue P5 effectuée.",
    )
    result = AuthorizeSubmissionPackageHandler(
        decision_gate_reader=_ReadySubmissionDecisionGateReader()
    ).execute(
        session=_Session(),
        command=command,
        context=_handler_context(),
    )

    assert result.result_code == "SUBMISSION_PACKAGE_AUTHORIZED"
    assert len(captured) == 1
    authorization = cast(Any, captured[0])
    assert authorization.package_version == 3
    assert authorization.manifest_sha256 == manifest_sha256
    assert authorization.state == "AUTHORIZED"


def test_authorize_handler_rejects_stale_package_version() -> None:
    package = SimpleNamespace(
        id=uuid4(),
        case_id=uuid4(),
        version=3,
        manifest_json={},
        manifest_sha256=hashlib.sha256(b"{}").hexdigest(),
    )
    command = AuthorizeSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        authorization_id=uuid4(),
        submission_package_id=package.id,
        expected_package_version=2,
        rationale="Revue P5 effectuée.",
    )

    with pytest.raises(CommandExecutionError, match="VERSION_CONFLICT"):
        AuthorizeSubmissionPackageHandler(
            decision_gate_reader=_ReadySubmissionDecisionGateReader()
        ).execute(
            session=_handler_session([package]),
            command=command,
            context=_handler_context(),
        )


@pytest.mark.parametrize(
    ("preparation", "error"),
    [
        (None, "NOT_FOUND_OR_FORBIDDEN"),
        (SimpleNamespace(aggregate_revision=1, state="DRAFT"), "VERSION_CONFLICT"),
        (SimpleNamespace(aggregate_revision=2, state="DRAFT"), "PREPARATION_NOT_GENERATED"),
    ],
)
def test_prepare_handler_rejects_invalid_preparation_states(
    preparation: SimpleNamespace | None, error: str
) -> None:
    command = _prepare_submission_command(expected_revision=2)
    if error == "VERSION_CONFLICT" and preparation is not None:
        cast(Any, preparation).aggregate_revision = 1
    with pytest.raises(CommandExecutionError, match=error):
        PrepareSubmissionPackageHandler().execute(
            session=_handler_session([preparation]),
            command=command,
            context=_handler_context(),
        )


@pytest.mark.parametrize("readiness", [None, SimpleNamespace(state="BLOCKED")])
def test_prepare_handler_rejects_missing_or_blocked_readiness(readiness: object) -> None:
    preparation = SimpleNamespace(
        aggregate_revision=2,
        state="GENERATED",
        id=uuid4(),
        case_id=uuid4(),
    )
    command = _prepare_submission_command(expected_revision=2)
    error = "READINESS_NOT_FOUND" if readiness is None else "PREPARATION_BLOCKED"
    with pytest.raises(CommandExecutionError, match=error):
        PrepareSubmissionPackageHandler().execute(
            session=_handler_session([preparation, readiness]),
            command=command,
            context=_handler_context(),
        )


def test_prepare_handler_requires_generated_technical_document() -> None:
    preparation = SimpleNamespace(
        aggregate_revision=2,
        state="GENERATED",
        id=uuid4(),
        case_id=uuid4(),
    )
    readiness = SimpleNamespace(state="READY")
    command = _prepare_submission_command(expected_revision=2)
    with pytest.raises(CommandExecutionError, match="TECHNICAL_DOCUMENT_REQUIRED"):
        PrepareSubmissionPackageHandler().execute(
            session=_handler_session([preparation, readiness, None]),
            command=command,
            context=_handler_context(),
        )


def test_prepare_handler_rejects_non_patron_context() -> None:
    command = _prepare_submission_command(expected_revision=1)
    with pytest.raises(CommandExecutionError, match="SUBMISSION_PATRON_REQUIRED"):
        PrepareSubmissionPackageHandler().execute(
            session=_handler_session([]),
            command=command,
            context=_handler_context(actor_kind=ActorKind.COLLABORATEUR.value),
        )


def test_final_control_keeps_legacy_unknown_and_does_not_create_a_human_act(
    services, session_factory
) -> None:
    _, submission = services
    actor, preparation_id, case_id = _prepare_generated_document(services, session_factory)
    _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    result = submission.prepare(
        actor=actor,
        command=PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            preparation_package_id=preparation_id,
            expected_preparation_revision=3,
        ),
        now=NOW,
    )
    package_id = UUID(result.aggregate_refs[0]["aggregate_id"])
    with session_factory() as session:
        before = session.scalar(sa.select(sa.func.count()).select_from(DomainEventRecord))
    from app.modules.submission.infrastructure.models import SubmissionSignatureRecord

    protected_id = uuid4()
    with session_factory.begin() as session:
        package = session.get(SubmissionPackageRecord, package_id)
        session.add(
            SubmissionSignatureRecord(
                id=protected_id,
                tenant_id=actor.tenant_id,
                submission_package_id=package_id,
                case_id=case_id,
                provider="TEST_PROVIDER",
                signer_membership_id=actor.membership_id,
                expected_package_version=package.version,
                manifest_sha256=package.manifest_sha256,
                status="SIGNED",
                actor_id=actor.actor_id,
                membership_id=actor.membership_id,
                command_id=uuid4(),
                idempotency_key=uuid4(),
            )
        )
    report = submission.read_final_control(actor=actor, submission_package_id=package_id, now=NOW)
    assert report.state == "UNKNOWN"
    assert report.source_state == report.conformity == report.signature_verification == "UNKNOWN"
    assert report.p5_authorization_status == "NOT_RECORDED"
    assert report.external_submission == "NOT_PERFORMED"
    assert not report.requirements and not report.signature_records
    assert str(protected_id) not in report.model_dump_json()
    assert report.signature_visibility == "RESTRICTED"
    assert all(item.presence == "UNKNOWN" for item in report.files)
    with session_factory() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(DomainEventRecord)) == before
    _authorize_package(submission, actor, package_id)
    after = submission.read_final_control(actor=actor, submission_package_id=package_id, now=NOW)
    assert after.p5_authorization_status == "RECORDED"
    assert after.conformity == after.signature_verification == "UNKNOWN"
    other_tenant = replace(actor, tenant_id=uuid4())
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        submission.read_final_control(actor=other_tenant, submission_package_id=package_id, now=NOW)


def _seed_released_price(session_factory, *, actor, case_id, snapshot_id):
    from app.modules.membership.application.buyer_price_preview import project_commercial_price
    from app.modules.pricing.infrastructure.models.buyer_price_draft import (
        BuyerPriceDraftRecord,
        BuyerPriceDraftVersionRecord,
    )
    from app.modules.pricing.infrastructure.models.buyer_price_release import (
        buyer_price_release_acts,
    )
    from app.platform.security.models import TenantMembershipRecord

    document_id, release_id = uuid4(), uuid4()
    preview = {
        "schema_version": 1,
        "state": "PRIVATE_PREVIEW",
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "currency_code": "EUR",
        "lines": [
            {
                "lot_reference": "1",
                "buyer_label": "Offre synthétique relue",
                "quantity_decimal": "1",
                "unit": "forfait",
                "amount_minor": 100000,
                "unit_price_ht_minor": 100000,
                "missing": [],
            }
        ],
    }
    private = json.dumps(preview, sort_keys=True, separators=(",", ":"))
    private_sha = hashlib.sha256(private.encode()).hexdigest()
    commercial = project_commercial_price(preview)
    with session_factory.begin() as session:
        case = session.scalar(
            sa.select(CaseRecord).where(
                CaseRecord.tenant_id == actor.tenant_id, CaseRecord.id == case_id
            )
        )
        session.get(TenantMembershipRecord, actor.membership_id).role = "PATRON_ADMIN"
        session.add(
            BuyerPriceDraftRecord(
                id=document_id, tenant_id=actor.tenant_id, case_id=case_id, aggregate_revision=1
            )
        )
        session.flush()
        session.add(
            BuyerPriceDraftVersionRecord(
                id=uuid4(),
                tenant_id=actor.tenant_id,
                document_id=document_id,
                case_id=case_id,
                version=1,
                report_id=snapshot_id,
                report_revision=4,
                content_text=private,
                content_sha256=private_sha,
                patron_membership_id=actor.membership_id,
            )
        )
        session.flush()
        session.execute(
            buyer_price_release_acts.insert().values(
                id=release_id,
                tenant_id=actor.tenant_id,
                case_id=case_id,
                document_id=document_id,
                version=1,
                private_sha256=private_sha,
                commercial_sha256=hashlib.sha256(commercial).hexdigest(),
                commercial_content=commercial.decode(),
                justification="Acte de test synthétique",
                patron_membership_id=actor.membership_id,
                created_at=NOW,
                dce_version_id=case.applicable_dce_version_id,
                case_scope_fingerprint=case.scope_fingerprint,
                case_revision=case.aggregate_revision,
            )
        )
    return release_id, commercial


@pytest.mark.db
def test_selected_released_price_is_frozen_exported_and_rechecked(services, session_factory):
    _, submission = services
    actor, preparation_id, case_id = _prepare_generated_document(services, session_factory)
    snapshot_id = _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    release_id, commercial = _seed_released_price(
        session_factory, actor=actor, case_id=case_id, snapshot_id=snapshot_id
    )
    catalogue = submission.list_preparations(actor=actor, case_id=case_id, now=NOW)
    assert catalogue["case_id"] == str(case_id)
    assert catalogue["items"][0]["package_id"] == str(preparation_id)
    assert catalogue["items"][0]["revision"] == 3
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        submission.list_preparations(actor=actor, case_id=uuid4(), now=NOW)
    options = submission.list_price_releases(
        actor=actor, preparation_package_id=preparation_id, now=NOW
    )
    assert options["preparation_package_id"] == str(preparation_id)
    assert [i["release_id"] for i in options["items"]] == [str(release_id)]
    with pytest.raises(PermissionError):
        submission.list_price_releases(
            actor=replace(actor, actor_kind=ActorKind.COLLABORATEUR),
            preparation_package_id=preparation_id,
            now=NOW,
        )
    command = PrepareSubmissionPackageCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        preparation_package_id=preparation_id,
        expected_preparation_revision=3,
        buyer_price_release_id=release_id,
    )
    receipt = submission.prepare(actor=actor, command=command, now=NOW)
    package_id = UUID(receipt.aggregate_refs[0]["aggregate_id"])
    manifest = submission.read_manifest(actor=actor, submission_package_id=package_id, now=NOW)
    price = [e for e in manifest["manifest"]["entries"] if e["kind"] == "RELEASED_BUYER_PRICE"]
    assert len(price) == 1 and price[0]["release_id"] == str(release_id)
    with pytest.raises(CommandExecutionError, match="PRICE_MANIFEST_SHA256_REQUIRED"):
        _authorize_package(submission, actor, package_id)
    submission.authorize(
        actor=actor,
        now=NOW,
        command=AuthorizeSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            authorization_id=uuid4(),
            submission_package_id=package_id,
            expected_package_version=1,
            expected_manifest_sha256=manifest["manifest_sha256"],
            rationale="Contrôle synthétique exact",
        ),
    )
    second = submission.prepare(
        actor=actor,
        now=NOW,
        command=command.model_copy(update={"command_id": uuid4(), "idempotency_key": uuid4()}),
    )
    second_id = UUID(second.aggregate_refs[0]["aggregate_id"])
    second_manifest = submission.read_manifest(
        actor=actor, submission_package_id=second_id, now=NOW
    )
    assert second_manifest["authorization_status"] == "NOT_AUTHORIZED"
    listed = submission.list_packages(actor=actor, case_id=case_id, now=NOW)
    assert listed["case_id"] == str(case_id) and listed["coverage"] == "PARTIAL"
    assert {row["package_id"] for row in listed["items"]} == {str(package_id), str(second_id)}
    assert {row["package_version"] for row in listed["items"]} == {1, 2}
    assert all(
        set(row) == {"package_id", "package_version", "manifest_sha256", "created_at"}
        for row in listed["items"]
    )
    assert submission.list_packages(actor=actor, case_id=case_id, now=NOW) == listed
    _, _, foreign_case_id, _ = _seed(session_factory)
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        submission.list_packages(actor=actor, case_id=foreign_case_id, now=NOW)
    for forbidden in [
        replace(actor, actor_kind=ActorKind.COLLABORATEUR),
        replace(actor, mfa_verified_at=None),
    ]:
        with pytest.raises(PermissionError):
            submission.list_packages(actor=forbidden, case_id=case_id, now=NOW)
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        submission.list_packages(actor=actor, case_id=uuid4(), now=NOW)
    archive = submission.export(actor=actor, submission_package_id=package_id, now=NOW)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        assert bundle.read("buyer-price.json") == commercial
        assert hashlib.sha256(bundle.read("buyer-price.json")).hexdigest() == price[0]["sha256"]
        assert b"gross_margin" not in bundle.read("buyer-price.json")
    control = submission.read_final_control(actor=actor, submission_package_id=package_id, now=NOW)
    assert any(f.archive_path == "buyer-price.json" for f in control.files)
    assert "RELEASED_BUYER_PRICE" not in control.entries_without_exported_file
    with session_factory.begin() as session:
        case = session.scalar(
            sa.select(CaseRecord).where(
                CaseRecord.id == case_id, CaseRecord.tenant_id == actor.tenant_id
            )
        )
        case.aggregate_revision += 1
    with pytest.raises(CommandExecutionError, match="BUYER_PRICE_RELEASE_STALE"):
        submission.authorize(
            actor=actor,
            now=NOW,
            command=AuthorizeSubmissionPackageCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                authorization_id=uuid4(),
                submission_package_id=second_id,
                expected_package_version=2,
                expected_manifest_sha256=second_manifest["manifest_sha256"],
                rationale="Nouvelle revue requise",
            ),
        )
    assert (
        submission.list_price_releases(actor=actor, preparation_package_id=preparation_id, now=NOW)[
            "items"
        ]
        == []
    )
    with pytest.raises(CommandExecutionError, match="BUYER_PRICE_RELEASE_STALE"):
        submission.export(actor=actor, submission_package_id=package_id, now=NOW)
    control = submission.read_final_control(actor=actor, submission_package_id=package_id, now=NOW)
    assert (
        next(f for f in control.files if f.archive_path == "buyer-price.json").presence == "UNKNOWN"
    )

    fresh_release, fresh_content = _seed_released_price(
        session_factory, actor=actor, case_id=case_id, snapshot_id=snapshot_id
    )
    rebuilt = submission.prepare(
        actor=actor,
        now=NOW,
        command=command.model_copy(
            update={
                "command_id": uuid4(),
                "idempotency_key": uuid4(),
                "buyer_price_release_id": fresh_release,
            }
        ),
    )
    rebuilt_id = UUID(rebuilt.aggregate_refs[0]["aggregate_id"])
    rebuilt_manifest = submission.read_manifest(
        actor=actor, submission_package_id=rebuilt_id, now=NOW
    )
    assert rebuilt_manifest["authorization_status"] == "NOT_AUTHORIZED"
    assert rebuilt_manifest["manifest_sha256"] != manifest["manifest_sha256"]
    submission.authorize(
        actor=actor,
        now=NOW,
        command=AuthorizeSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            authorization_id=uuid4(),
            submission_package_id=rebuilt_id,
            expected_package_version=3,
            expected_manifest_sha256=rebuilt_manifest["manifest_sha256"],
            rationale="Nouvelle revue synthétique",
        ),
    )
    with zipfile.ZipFile(
        io.BytesIO(submission.export(actor=actor, submission_package_id=rebuilt_id, now=NOW))
    ) as bundle:
        assert bundle.read("buyer-price.json") == fresh_content


@pytest.mark.db
def test_package_catalogue_is_limited_and_ordered_without_returning_prices(
    services, session_factory
):
    _, submission = services
    actor, preparation_id, case_id = _prepare_generated_document(services, session_factory)
    snapshot_id = _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    release_id, _ = _seed_released_price(
        session_factory, actor=actor, case_id=case_id, snapshot_id=snapshot_id
    )
    assert submission.list_packages(actor=actor, case_id=case_id, now=NOW)["items"] == []
    for index in range(23):
        submission.prepare(
            actor=actor,
            now=NOW + timedelta(seconds=index),
            command=PrepareSubmissionPackageCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                preparation_package_id=preparation_id,
                expected_preparation_revision=3,
                buyer_price_release_id=release_id,
            ),
        )
    bounded = submission.list_packages(
        actor=actor, case_id=case_id, now=NOW + timedelta(seconds=23)
    )
    assert len(bounded["items"]) == 20
    assert [row["package_version"] for row in bounded["items"]] == list(range(23, 3, -1))
    assert all(
        set(row) == {"package_id", "package_version", "manifest_sha256", "created_at"}
        for row in bounded["items"]
    )


@pytest.mark.db
@pytest.mark.parametrize("replacement", ["publication", "document", "scope", "dce"])
def test_released_price_refuses_replaced_sources(services, session_factory, replacement):
    from app.modules.pricing.infrastructure.models.buyer_price_draft import BuyerPriceDraftRecord
    from app.modules.submission.infrastructure.buyer_price import read_released_price

    actor, preparation_id, case_id = _prepare_generated_document(services, session_factory)
    snapshot_id = _publish_snapshot(session_factory, tenant_id=actor.tenant_id, case_id=case_id)
    release_id, _ = _seed_released_price(
        session_factory, actor=actor, case_id=case_id, snapshot_id=snapshot_id
    )
    with session_factory.begin() as session:
        if replacement == "publication":
            old = session.scalar(
                sa.select(FinancialReportSnapshotRecord).where(
                    FinancialReportSnapshotRecord.id == snapshot_id
                )
            )
            values = {column.name: getattr(old, column.name) for column in old.__table__.columns}
            values.update(id=uuid4(), published_at=NOW + timedelta(seconds=1))
            session.add(FinancialReportSnapshotRecord(**values))
        elif replacement == "document":
            root = session.scalar(
                sa.select(BuyerPriceDraftRecord).where(BuyerPriceDraftRecord.case_id == case_id)
            )
            root.aggregate_revision += 1
        else:
            case = session.scalar(sa.select(CaseRecord).where(CaseRecord.id == case_id))
            if replacement == "scope":
                case.scope_fingerprint = "0" * 64
            else:
                case.applicable_dce_version_id = None
    with (
        session_factory.begin() as session,
        pytest.raises(CommandExecutionError, match="BUYER_PRICE_RELEASE_STALE"),
    ):
        read_released_price(
            session=session, tenant_id=actor.tenant_id, case_id=case_id, release_id=release_id
        )

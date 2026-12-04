from __future__ import annotations

import hashlib
import json
import tempfile
import zipfile
from contextlib import suppress
from datetime import datetime
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.decision.domain.submission_gate import evaluate_submission_gate
from app.modules.enterprise.infrastructure.document_verification import (
    current_document_verification_status,
)
from app.modules.enterprise.infrastructure.models import (
    CaseCapabilityProposalRecord,
    EnterpriseCapabilityProofLinkRecord,
    EnterpriseCapabilityRecord,
    EnterpriseCapabilityVersionRecord,
    EnterpriseDocumentRecord,
)
from app.modules.preparation.infrastructure.models import (
    GeneratedTechnicalDocumentRecord,
    PreparationPackageRecord,
    PreparationReadinessRecord,
    PreparationResponsePlanRecord,
)
from app.modules.pricing.infrastructure.models import FinancialReportSnapshotRecord
from app.modules.submission.application.commands import (
    AuthorizeSubmissionPackageCommand,
    PrepareSubmissionPackageCommand,
)
from app.modules.submission.application.notifications import SUBMISSION_EXPORT_EMAIL_TOPIC
from app.modules.submission.application.ports import (
    SubmissionDecisionGateReader,
    SubmissionPreparationSourceReader,
)
from app.modules.submission.infrastructure.buyer_price import (
    manifest_price_files,
    read_released_price,
)
from app.modules.submission.infrastructure.models import (
    SubmissionPackageAuthorizationRecord,
    SubmissionPackageRecord,
)
from app.modules.submission.public.final_control_contracts import (
    PublishedPricingReference,
    SubmissionPricingReference,
)
from app.platform.events.dispatcher import (
    CommandContext,
    CommandDispatcher,
    CommandExecutionError,
    CommandHandler,
    DispatchResult,
    HandlerOutcome,
    PendingDomainEvent,
)
from app.platform.persistence.models import DomainEventRecord, OutboxMessageRecord
from app.platform.security.audit import (
    AuditEventType,
    AuditOutcome,
    AuditSeverity,
    SecurityAuditEntry,
    SecurityAuditWriter,
)
from app.platform.security.authorization import (
    AuthorizationPolicyPort,
    AuthorizationRequest,
    AuthorizationResource,
)
from app.platform.security.capabilities import Capability
from app.platform.security.context import ActorContext, ActorKind, DataClassification
from app.platform.storage.ports import GeneratedDocumentStorage

_C10_CANDIDATE_QUALIFIED = "smartao.c10_candidate_qualified"
_C10_P5_QUALIFIED = "smartao.c10_p5_qualified"
_C10_EXPORT_QUALIFIED = "smartao.c10_export_qualified"


def _mark_c10_transaction_qualified(session: Session, setting_name: str) -> None:
    # Transaction-local markers let the migration reject writes from pre-C10 binaries.
    session.execute(sa.select(sa.func.set_config(setting_name, "1", True)))


class SubmissionPackageService:
    """Patron-only orchestration for an immutable package ready for human submission."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session],
        dispatcher: CommandDispatcher,
        policy: AuthorizationPolicyPort,
        storage: GeneratedDocumentStorage | None = None,
        audit_writer: SecurityAuditWriter | None = None,
        decision_gate_reader: SubmissionDecisionGateReader | None = None,
        preparation_source_reader: SubmissionPreparationSourceReader | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._dispatcher = dispatcher
        self._policy = policy
        self._storage = storage
        self._audit_writer = audit_writer or SecurityAuditWriter()
        self._decision_gate_reader = decision_gate_reader
        self._preparation_source_reader = preparation_source_reader

    def export(self, *, actor: ActorContext, submission_package_id: UUID, now: datetime) -> bytes:
        if actor.actor_kind is not ActorKind.PATRON_ADMIN or actor.membership_id is None:
            raise PermissionError("SUBMISSION_PATRON_REQUIRED")
        if self._storage is None:
            raise RuntimeError("SUBMISSION_EXPORT_STORAGE_NOT_CONFIGURED")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="SUBMISSION_PACKAGE",
                    resource_id=submission_package_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=True,
            ),
        )
        if not decision.allowed:
            raise PermissionError(decision.code)
        with self._session_factory.begin() as session:
            record = session.scalar(
                sa.select(SubmissionPackageRecord).where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.id == submission_package_id,
                )
            )
            if record is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            manifest_bytes = json.dumps(
                record.manifest_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            if hashlib.sha256(manifest_bytes).hexdigest() != record.manifest_sha256:
                raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
            schema_version = record.manifest_json.get("schema_version")
            preparation_source = record.manifest_json.get("preparation_source")
            if schema_version not in {2, 3} or (schema_version == 3) != (
                preparation_source is not None
            ):
                raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
            if preparation_source is not None:
                if (
                    self._preparation_source_reader is None
                    or not isinstance(preparation_source, dict)
                    or record.preparation_package_id is None
                ):
                    raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
                try:
                    current_source = self._preparation_source_reader.read(
                        session=session,
                        preparation_package_id=record.preparation_package_id,
                        source=preparation_source,
                        context=CommandContext(
                            tenant_id=actor.tenant_id,
                            actor_id=actor.actor_id,
                            actor_kind=actor.actor_kind.value,
                            received_at=now,
                            identity_id=actor.identity_id,
                            membership_id=actor.membership_id,
                            session_id=actor.session_id,
                            case_id=record.case_id,
                            correlation_id=actor.correlation_id,
                        ),
                    )
                except CommandExecutionError as error:
                    raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN") from error
                if current_source is None or current_source != preparation_source:
                    raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
            document = session.scalar(
                sa.select(GeneratedTechnicalDocumentRecord).where(
                    GeneratedTechnicalDocumentRecord.tenant_id == actor.tenant_id,
                    GeneratedTechnicalDocumentRecord.id == record.technical_document_id,
                )
            )
            if document is None:
                raise CommandExecutionError("TECHNICAL_DOCUMENT_REQUIRED")
            self._assert_decision_gate(
                session=session,
                tenant_id=actor.tenant_id,
                case_id=record.case_id,
            )
            self._assert_package_authorized(
                session=session,
                tenant_id=actor.tenant_id,
                package=record,
            )
            try:
                technical_bytes = self._storage.read(storage_key=document.storage_key)
            except OSError as error:
                if preparation_source is None:
                    raise
                raise CommandExecutionError("SUBMISSION_DOCUMENT_UNKNOWN") from error
            if preparation_source is not None:
                entries = record.manifest_json.get("entries")
                matching_entries = (
                    [
                        entry
                        for entry in entries
                        if isinstance(entry, dict)
                        and entry.get("kind") == document.document_kind
                        and entry.get("document_id") == str(document.id)
                        and entry.get("version") == document.version
                    ]
                    if isinstance(entries, list)
                    else []
                )
                content_sha256 = hashlib.sha256(technical_bytes).hexdigest()
                if (
                    len(matching_entries) != 1
                    or document.content_sha256 != content_sha256
                    or matching_entries[0].get("sha256") != content_sha256
                    or matching_entries[0].get("content_format", "MARKDOWN")
                    != document.content_format
                ):
                    raise CommandExecutionError("SUBMISSION_DOCUMENT_UNKNOWN")
            annex_files = []
            if preparation_source is not None and preparation_source.get("annexes"):
                from app.modules.preparation.infrastructure.annexes import frozen_annex_bytes

                expected_annexes = [
                    {"kind": "SOURCE_ANNEX", **item} for item in preparation_source["annexes"]
                ]
                if [
                    item
                    for item in record.manifest_json["entries"]
                    if item.get("kind") == "SOURCE_ANNEX"
                ] != expected_annexes:
                    raise CommandExecutionError("SUBMISSION_DOCUMENT_UNKNOWN")
                annex_files = [
                    (
                        item["archive_path"],
                        frozen_annex_bytes(
                            self._storage,
                            tenant_id=actor.tenant_id,
                            package_id=record.preparation_package_id,
                            snapshot_id=preparation_source["snapshot_id"],
                            item=item,
                        ),
                    )
                    for item in preparation_source["annexes"]
                ]
            price_files = manifest_price_files(session=session, package=record)
            with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as archive:
                with zipfile.ZipFile(
                    archive,
                    "w",
                    compression=zipfile.ZIP_DEFLATED,
                    compresslevel=6,
                ) as bundle:
                    for name, content in (
                        ("manifest.json", manifest_bytes),
                        (
                            f"technical-response.{document.content_format.lower()}"
                            if document.content_format in {"DOCX", "XLSX"}
                            else "technical-response.md",
                            technical_bytes,
                        ),
                        *annex_files,
                        *price_files,
                    ):
                        info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                        info.compress_type = zipfile.ZIP_DEFLATED
                        info.external_attr = 0o600 << 16
                        bundle.writestr(info, content)
                archive.seek(0)
                archive_bytes = archive.read()
            archive_sha256 = hashlib.sha256(archive_bytes).hexdigest()
            event_id = uuid4()
            payload = {
                "submission_package_id": str(submission_package_id),
                "manifest_sha256": record.manifest_sha256,
                "archive_sha256": archive_sha256,
                "delivery": "DOWNLOAD",
            }
            email_payload = {
                "submission_package_id": str(submission_package_id),
                "delivery": "EXPORT_READY",
            }
            if preparation_source is not None:
                _mark_c10_transaction_qualified(session, _C10_EXPORT_QUALIFIED)
            self._audit_writer.record(
                session=session,
                entry=SecurityAuditEntry(
                    occurred_at=now,
                    tenant_id=actor.tenant_id,
                    actor_id=actor.actor_id,
                    identity_id=actor.identity_id,
                    session_id=actor.session_id,
                    actor_kind=actor.actor_kind.value,
                    auth_strength=None,
                    event_type=AuditEventType.SUBMISSION_PACKAGE_EXPORTED,
                    outcome=AuditOutcome.SUCCEEDED,
                    severity=AuditSeverity.INFO,
                    action="submission.export",
                    resource_type="SUBMISSION_PACKAGE",
                    resource_id=submission_package_id,
                    case_id=record.case_id,
                    correlation_id=actor.correlation_id,
                    command_id=None,
                    request_id=None,
                    source_ip_hash=None,
                    user_agent_family=None,
                    reason_code=None,
                    metadata={"channel": "download"},
                ),
            )
            session.add(
                DomainEventRecord(
                    id=event_id,
                    tenant_id=actor.tenant_id,
                    aggregate_type="SubmissionPackage",
                    aggregate_id=submission_package_id,
                    aggregate_revision=record.version,
                    event_type="SubmissionPackageExported",
                    payload_version=1,
                    payload_json=payload,
                    actor_id=actor.actor_id,
                    command_id=None,
                    correlation_id=actor.correlation_id,
                    causation_id=None,
                    occurred_at=now,
                )
            )
            session.add(
                OutboxMessageRecord(
                    id=uuid4(),
                    tenant_id=actor.tenant_id,
                    event_id=event_id,
                    topic="submission.package.exported",
                    payload_version=1,
                    payload_json=payload,
                    status="PENDING",
                    attempt_count=0,
                    next_attempt_at=now,
                    published_at=None,
                    last_error_code=None,
                    dedupe_key=f"submission-export:{event_id}",
                )
            )
            session.add(
                OutboxMessageRecord(
                    id=uuid4(),
                    tenant_id=actor.tenant_id,
                    event_id=event_id,
                    topic=SUBMISSION_EXPORT_EMAIL_TOPIC,
                    payload_version=1,
                    payload_json=email_payload,
                    status="PENDING",
                    attempt_count=0,
                    next_attempt_at=now,
                    published_at=None,
                    last_error_code=None,
                    dedupe_key=f"submission-export-email:{event_id}",
                )
            )
        return archive_bytes

    def authorize(
        self,
        *,
        actor: ActorContext,
        command: AuthorizeSubmissionPackageCommand,
        now: datetime,
    ) -> DispatchResult:
        if (
            actor.actor_kind not in {ActorKind.PATRON_ADMIN, ActorKind.PATRON_DELEGATE}
            or not actor.membership_is_active
        ):
            raise PermissionError("SUBMISSION_PATRON_REQUIRED")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="SUBMISSION_PACKAGE",
                    resource_id=command.submission_package_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=True,
            ),
        )
        if not decision.allowed:
            raise PermissionError(decision.code)
        return self._dispatcher.dispatch(
            command=command,
            context=CommandContext(
                tenant_id=actor.tenant_id,
                actor_id=actor.actor_id,
                actor_kind=actor.actor_kind.value,
                received_at=now,
                identity_id=actor.identity_id,
                membership_id=actor.membership_id,
                session_id=actor.session_id,
                correlation_id=actor.correlation_id,
            ),
        )

    def read_manifest(
        self, *, actor: ActorContext, submission_package_id: UUID, now: datetime
    ) -> dict[str, object]:
        self._authorize_read(actor=actor, submission_package_id=submission_package_id, now=now)
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(SubmissionPackageRecord).where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.id == submission_package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            manifest_bytes = json.dumps(
                package.manifest_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            if hashlib.sha256(manifest_bytes).hexdigest() != package.manifest_sha256:
                raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
            authorization = session.scalar(
                sa.select(SubmissionPackageAuthorizationRecord).where(
                    SubmissionPackageAuthorizationRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageAuthorizationRecord.submission_package_id == package.id,
                    SubmissionPackageAuthorizationRecord.package_version == package.version,
                    SubmissionPackageAuthorizationRecord.manifest_sha256 == package.manifest_sha256,
                    SubmissionPackageAuthorizationRecord.state == "AUTHORIZED",
                )
            )
            return {
                "submission_package_id": package.id,
                "package_version": package.version,
                "state": package.state,
                "manifest_sha256": package.manifest_sha256,
                "manifest": package.manifest_json,
                "source_origin_state": "RECORDED"
                if package.manifest_json.get("preparation_source")
                else "UNKNOWN",
                "authorization_status": "AUTHORIZED"
                if authorization is not None
                else "NOT_AUTHORIZED",
                "external_submission": "NOT_PERFORMED",
            }

    def _authorize_read(self, *, actor, submission_package_id, now):
        if (
            actor.actor_kind not in {ActorKind.PATRON_ADMIN, ActorKind.PATRON_DELEGATE}
            or not actor.membership_is_active
        ):
            raise PermissionError("SUBMISSION_PATRON_REQUIRED")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="SUBMISSION_PACKAGE",
                    resource_id=submission_package_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
            ),
        )
        if not decision.allowed:
            raise PermissionError(decision.code)

    def read_final_control(self, *, actor, submission_package_id, now):
        from app.modules.submission.application.final_control import build_final_control

        self._authorize_read(actor=actor, submission_package_id=submission_package_id, now=now)
        with self._session_factory.begin() as session:
            package = session.scalar(
                sa.select(SubmissionPackageRecord).where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.id == submission_package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            raw = json.dumps(
                package.manifest_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            if hashlib.sha256(raw).hexdigest() != package.manifest_sha256:
                raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
            source = package.manifest_json.get("preparation_source")
            coverage = None
            source_state = "UNKNOWN"
            if source is not None and self._preparation_source_reader is not None:
                try:
                    coverage = self._preparation_source_reader.read_final_coverage(
                        session=session,
                        preparation_package_id=package.preparation_package_id,
                        source=source,
                        context=CommandContext(
                            tenant_id=actor.tenant_id,
                            actor_id=actor.actor_id,
                            actor_kind=actor.actor_kind.value,
                            received_at=now,
                            identity_id=actor.identity_id,
                            membership_id=actor.membership_id,
                            session_id=actor.session_id,
                            case_id=package.case_id,
                            correlation_id=actor.correlation_id,
                        ),
                    )
                    source_state = "CURRENT" if coverage is not None else "UNKNOWN"
                except CommandExecutionError:
                    source_state = "REVIEW_REQUIRED"
            authorization = session.scalar(
                sa.select(SubmissionPackageAuthorizationRecord).where(
                    SubmissionPackageAuthorizationRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageAuthorizationRecord.submission_package_id == package.id,
                    SubmissionPackageAuthorizationRecord.package_version == package.version,
                    SubmissionPackageAuthorizationRecord.manifest_sha256 == package.manifest_sha256,
                    SubmissionPackageAuthorizationRecord.state == "AUTHORIZED",
                )
            )
            pricing_reference = SubmissionPricingReference()
            if package.manifest_json.get("submission_mode") == "CANDIDATURE_ONLY":
                pricing_reference = SubmissionPricingReference(
                    state="NOT_APPLICABLE", reason_code="CANDIDATURE_ONLY"
                )
            else:
                entries = package.manifest_json.get("entries")
                references = [
                    entry
                    for entry in (entries if isinstance(entries, list) else [])
                    if isinstance(entry, dict) and entry.get("kind") == "OFFICIAL_PRICING_VERSION"
                ]
                if (
                    len(references) == 1
                    and references[0].get("snapshot_id") == str(package.financial_snapshot_id)
                    and type(references[0].get("revision")) is int
                    and references[0]["revision"] == package.financial_snapshot_revision
                ):
                    published = sa.select(FinancialReportSnapshotRecord).where(
                        FinancialReportSnapshotRecord.tenant_id == actor.tenant_id,
                        FinancialReportSnapshotRecord.case_id == package.case_id,
                        FinancialReportSnapshotRecord.state == "PUBLISHED",
                    )
                    referenced = session.scalar(
                        published.where(
                            FinancialReportSnapshotRecord.id == package.financial_snapshot_id,
                            FinancialReportSnapshotRecord.aggregate_revision
                            == package.financial_snapshot_revision,
                        )
                    )
                    latest = session.scalar(
                        published.order_by(
                            FinancialReportSnapshotRecord.published_at.desc(),
                            FinancialReportSnapshotRecord.id.desc(),
                        ).limit(1)
                    )
                    if referenced is not None and latest is not None:
                        current = referenced.id == latest.id and (
                            referenced.aggregate_revision == latest.aggregate_revision
                        )
                        pricing_reference = SubmissionPricingReference(
                            state="CURRENT" if current else "REVIEW_REQUIRED",
                            referenced=PublishedPricingReference(
                                report_id=referenced.id, revision=referenced.aggregate_revision
                            ),
                            latest_published=PublishedPricingReference(
                                report_id=latest.id, revision=latest.aggregate_revision
                            ),
                            reason_code="LATEST_PUBLISHED_REFERENCE"
                            if current
                            else "NEWER_PUBLISHED_REPORT",
                        )
            price_current = False
            with suppress(CommandExecutionError):
                price_current = bool(manifest_price_files(session=session, package=package))
            return build_final_control(
                price_current=price_current,
                package=package,
                coverage=coverage,
                source_state=source_state,
                authorization=authorization,
                pricing_reference=pricing_reference,
            )

    def _assert_decision_gate(self, *, session: Session, tenant_id: UUID, case_id: UUID) -> None:
        if self._decision_gate_reader is None:
            raise CommandExecutionError("DECISION_GATE_NOT_CONFIGURED")
        snapshot = self._decision_gate_reader.read(
            session=session,
            tenant_id=tenant_id,
            case_id=case_id,
        )
        if snapshot is None:
            raise CommandExecutionError("DECISION_GATE_NOT_AVAILABLE")
        result = evaluate_submission_gate(snapshot)
        if not result.can_submit:
            raise CommandExecutionError("DECISION_SUBMISSION_BLOCKED")

    @staticmethod
    def _assert_package_authorized(
        *, session: Session, tenant_id: UUID, package: SubmissionPackageRecord
    ) -> None:
        authorization = session.scalar(
            sa.select(SubmissionPackageAuthorizationRecord).where(
                SubmissionPackageAuthorizationRecord.tenant_id == tenant_id,
                SubmissionPackageAuthorizationRecord.submission_package_id == package.id,
                SubmissionPackageAuthorizationRecord.package_version == package.version,
                SubmissionPackageAuthorizationRecord.manifest_sha256 == package.manifest_sha256,
                SubmissionPackageAuthorizationRecord.state == "AUTHORIZED",
            )
        )
        if authorization is None:
            raise CommandExecutionError("SUBMISSION_PACKAGE_NOT_AUTHORIZED")

    def list_preparations(self, *, actor, case_id, now):
        from app.modules.membership.infrastructure.buyer_price_drafts import _require_owner

        if actor.actor_kind is not ActorKind.PATRON_ADMIN:
            raise PermissionError("FORBIDDEN")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="CASE",
                    resource_id=case_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=True,
            ),
        )
        if not decision.allowed:
            raise PermissionError("FORBIDDEN")
        with self._session_factory.begin() as session:
            _require_owner(
                session,
                tenant_id=actor.tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            case = session.scalar(
                sa.select(CaseRecord).where(
                    CaseRecord.tenant_id == actor.tenant_id, CaseRecord.id == case_id
                )
            )
            if case is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            packages = session.scalars(
                sa.select(PreparationPackageRecord)
                .where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.case_id == case_id,
                )
                .order_by(
                    PreparationPackageRecord.created_at.desc(), PreparationPackageRecord.id.desc()
                )
                .limit(20)
            ).all()
            return {
                "case_id": str(case_id),
                "items": [
                    {
                        "package_id": str(p.id),
                        "revision": p.aggregate_revision,
                        "state": p.state,
                        "dce_version_id": str(p.dce_version_id),
                        "dce_current": p.dce_version_id == case.applicable_dce_version_id,
                    }
                    for p in packages
                ],
            }

    def list_packages(self, *, actor, case_id, now):
        from app.modules.membership.infrastructure.buyer_price_drafts import _require_owner

        if actor.actor_kind is not ActorKind.PATRON_ADMIN:
            raise PermissionError("FORBIDDEN")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="CASE",
                    resource_id=case_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=True,
            ),
        )
        if not decision.allowed:
            raise PermissionError("FORBIDDEN")
        with self._session_factory.begin() as session:
            _require_owner(
                session,
                tenant_id=actor.tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            case = session.scalar(
                sa.select(CaseRecord).where(
                    CaseRecord.tenant_id == actor.tenant_id, CaseRecord.id == case_id
                )
            )
            if case is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            packages = session.scalars(
                sa.select(SubmissionPackageRecord)
                .where(
                    SubmissionPackageRecord.tenant_id == actor.tenant_id,
                    SubmissionPackageRecord.case_id == case_id,
                )
                .order_by(
                    SubmissionPackageRecord.created_at.desc(), SubmissionPackageRecord.id.desc()
                )
                .limit(20)
            ).all()
            return {
                "case_id": str(case_id),
                "coverage": "PARTIAL",
                "items": [
                    {
                        "package_id": str(p.id),
                        "package_version": p.version,
                        "manifest_sha256": p.manifest_sha256,
                        "created_at": p.created_at.isoformat(),
                    }
                    for p in packages
                ],
            }

    def list_price_releases(self, *, actor, preparation_package_id, now):
        from app.modules.membership.infrastructure.buyer_price_drafts import _require_owner
        from app.modules.pricing.infrastructure.models.buyer_price_release import (
            buyer_price_release_acts,
        )

        if actor.actor_kind is not ActorKind.PATRON_ADMIN:
            raise PermissionError("FORBIDDEN")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="PREPARATION_PACKAGE_SUBMISSION",
                    resource_id=preparation_package_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=True,
            ),
        )
        if not decision.allowed:
            raise PermissionError("FORBIDDEN")
        with self._session_factory.begin() as session:
            _require_owner(
                session,
                tenant_id=actor.tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            preparation = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == preparation_package_id,
                )
            )
            if preparation is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            from app.modules.pricing.infrastructure.models.native_buyer_price import (
                native_price_releases,
            )

            candidates = sa.union_all(
                sa.select(
                    buyer_price_release_acts.c.id, buyer_price_release_acts.c.created_at
                ).where(
                    buyer_price_release_acts.c.tenant_id == actor.tenant_id,
                    buyer_price_release_acts.c.case_id == preparation.case_id,
                ),
                sa.select(native_price_releases.c.id, native_price_releases.c.created_at).where(
                    native_price_releases.c.tenant_id == actor.tenant_id,
                    native_price_releases.c.case_id == preparation.case_id,
                ),
            ).subquery()
            ids = session.scalars(
                sa.select(candidates.c.id)
                .order_by(candidates.c.created_at.desc(), candidates.c.id.desc())
                .limit(50)
            ).all()
            items = []
            for release_id in ids:
                try:
                    entry, _ = read_released_price(
                        session=session,
                        tenant_id=actor.tenant_id,
                        case_id=preparation.case_id,
                        release_id=release_id,
                    )
                except CommandExecutionError:
                    continue
                items.append(entry)
            return {"preparation_package_id": str(preparation_package_id), "items": items}

    def prepare(
        self,
        *,
        actor: ActorContext,
        command: PrepareSubmissionPackageCommand,
        now: datetime,
    ) -> DispatchResult:
        if actor.actor_kind is not ActorKind.PATRON_ADMIN or actor.membership_id is None:
            raise PermissionError("SUBMISSION_PATRON_REQUIRED")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.SUBMISSION_AUTHORIZE,
                resource=AuthorizationResource(
                    resource_type="PREPARATION_PACKAGE_SUBMISSION",
                    resource_id=command.preparation_package_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                ),
                evaluated_at=now,
                mfa_required=command.preparation_snapshot_source is not None
                or command.buyer_price_release_id is not None,
            ),
        )
        if not decision.allowed:
            raise PermissionError(decision.code)
        return self._dispatcher.dispatch(
            command=command,
            context=CommandContext(
                tenant_id=actor.tenant_id,
                actor_id=actor.actor_id,
                actor_kind=actor.actor_kind.value,
                received_at=now,
                identity_id=actor.identity_id,
                membership_id=actor.membership_id,
                session_id=actor.session_id,
                correlation_id=actor.correlation_id,
            ),
        )


class PrepareSubmissionPackageHandler:
    """Freeze server-resolved references; never claim external submission success."""

    def __init__(
        self,
        *,
        decision_gate_reader: SubmissionDecisionGateReader | None = None,
        preparation_source_reader: SubmissionPreparationSourceReader | None = None,
    ) -> None:
        self._decision_gate_reader = decision_gate_reader
        self._preparation_source_reader = preparation_source_reader

    def execute(
        self,
        *,
        session: Session,
        command: PrepareSubmissionPackageCommand,
        context: CommandContext,
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.PATRON_ADMIN.value or context.membership_id is None:
            raise CommandExecutionError("SUBMISSION_PATRON_REQUIRED")
        preparation = session.scalar(
            sa.select(PreparationPackageRecord)
            .where(
                PreparationPackageRecord.tenant_id == context.tenant_id,
                PreparationPackageRecord.id == command.preparation_package_id,
            )
            .with_for_update()
        )
        if preparation is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        if preparation.aggregate_revision != command.expected_preparation_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        if preparation.state not in {"GENERATED", "READY", "A_REVIEW"}:
            raise CommandExecutionError("PREPARATION_NOT_GENERATED")
        readiness = session.scalar(
            sa.select(PreparationReadinessRecord)
            .where(
                PreparationReadinessRecord.tenant_id == context.tenant_id,
                PreparationReadinessRecord.package_id == preparation.id,
            )
            .order_by(PreparationReadinessRecord.revision.desc())
            .limit(1)
        )
        if readiness is None:
            raise CommandExecutionError("READINESS_NOT_FOUND")
        if readiness.state == "BLOCKED":
            raise CommandExecutionError("PREPARATION_BLOCKED")
        document = session.scalar(
            sa.select(GeneratedTechnicalDocumentRecord)
            .where(
                GeneratedTechnicalDocumentRecord.tenant_id == context.tenant_id,
                GeneratedTechnicalDocumentRecord.package_id == preparation.id,
                GeneratedTechnicalDocumentRecord.state == "GENERATED",
            )
            .order_by(
                GeneratedTechnicalDocumentRecord.version.desc(),
                GeneratedTechnicalDocumentRecord.id.desc(),
            )
            .limit(1)
        )
        if document is None:
            raise CommandExecutionError("TECHNICAL_DOCUMENT_REQUIRED")
        submission_mode = getattr(command, "submission_mode", "FULL")
        candidature_only_reason = getattr(command, "candidature_only_reason", None)
        if submission_mode == "CANDIDATURE_ONLY" and not candidature_only_reason:
            raise CommandExecutionError("CANDIDATURE_ONLY_REASON_REQUIRED")
        snapshot = None
        if submission_mode == "FULL":
            snapshot = session.scalar(
                sa.select(FinancialReportSnapshotRecord)
                .where(
                    FinancialReportSnapshotRecord.tenant_id == context.tenant_id,
                    FinancialReportSnapshotRecord.case_id == preparation.case_id,
                    FinancialReportSnapshotRecord.state == "PUBLISHED",
                )
                .order_by(
                    FinancialReportSnapshotRecord.published_at.desc(),
                    FinancialReportSnapshotRecord.id.desc(),
                )
                .limit(1)
            )
            if snapshot is None:
                raise CommandExecutionError("OFFICIAL_PRICE_NOT_PUBLISHED")
        _assert_decision_gate(
            reader=self._decision_gate_reader,
            session=session,
            tenant_id=UUID(str(context.tenant_id)),
            case_id=preparation.case_id,
        )
        case = session.scalar(
            sa.select(CaseRecord).where(
                CaseRecord.tenant_id == context.tenant_id,
                CaseRecord.id == preparation.case_id,
            )
        )
        if case is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        source_ref = command.preparation_snapshot_source
        if self._preparation_source_reader is None:
            has_c10 = session.scalar(
                sa.select(PreparationResponsePlanRecord.id)
                .where(
                    PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                    PreparationResponsePlanRecord.package_id == preparation.id,
                )
                .limit(1)
            )
            if source_ref is not None or has_c10 is not None:
                raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
            origin = None
        else:
            origin = self._preparation_source_reader.read(
                session=session,
                preparation_package_id=preparation.id,
                source=source_ref.model_dump(mode="json") if source_ref is not None else None,
                context=context,
            )
        if origin is not None:
            document = session.scalar(
                sa.select(GeneratedTechnicalDocumentRecord).where(
                    GeneratedTechnicalDocumentRecord.tenant_id == context.tenant_id,
                    GeneratedTechnicalDocumentRecord.package_id == preparation.id,
                    GeneratedTechnicalDocumentRecord.id
                    == UUID(str(origin["technical_document_id"])),
                    GeneratedTechnicalDocumentRecord.version
                    == origin["technical_document_version"],
                    GeneratedTechnicalDocumentRecord.state == "GENERATED",
                )
            )
            if document is None or origin["readiness"] != {
                "revision": readiness.revision,
                "state": readiness.state,
                "blocker_codes": sorted(readiness.blocker_codes_json),
                "warning_codes": sorted(readiness.warning_codes_json),
            }:
                raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
        enterprise_entries = self._validated_enterprise_entries(
            session=session,
            preparation=preparation,
            context=context,
        )
        version = (
            session.scalar(
                sa.select(sa.func.coalesce(sa.func.max(SubmissionPackageRecord.version), 0)).where(
                    SubmissionPackageRecord.tenant_id == context.tenant_id,
                    SubmissionPackageRecord.preparation_package_id == preparation.id,
                )
            )
            + 1
        )
        entries: list[dict[str, object]] = [
            {
                "kind": document.document_kind,
                "document_id": str(document.id),
                "version": document.version,
                "sha256": document.content_sha256,
            }
        ]
        if document.content_format in {"DOCX", "XLSX"}:
            entries[0]["content_format"] = document.content_format
        if snapshot is not None:
            entries.append(
                {
                    "kind": "OFFICIAL_PRICING_VERSION",
                    "snapshot_id": str(snapshot.id),
                    "revision": snapshot.aggregate_revision,
                }
            )
        if command.buyer_price_release_id is not None:
            if submission_mode != "FULL":
                raise CommandExecutionError("BUYER_PRICE_NOT_APPLICABLE")
            price_entry, _ = read_released_price(
                session=session,
                tenant_id=context.tenant_id,
                case_id=preparation.case_id,
                release_id=command.buyer_price_release_id,
            )
            if (
                snapshot is None
                or case.applicable_dce_version_id != preparation.dce_version_id
                or price_entry["report_id"] != str(snapshot.id)
                or price_entry["report_revision"] != snapshot.aggregate_revision
            ):
                raise CommandExecutionError("BUYER_PRICE_RELEASE_STALE")
            entries.append(price_entry)
        entries.extend(enterprise_entries)
        if origin is not None and origin.get("annexes"):
            annexes = origin["annexes"]
            if not isinstance(annexes, list):
                raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
            entries.extend({"kind": "SOURCE_ANNEX", **item} for item in annexes)
        manifest = {
            "schema_version": 2,
            "submission_mode": command.submission_mode,
            "candidature_only_reason": command.candidature_only_reason,
            "case_id": str(preparation.case_id),
            "preparation_package_id": str(preparation.id),
            "dce_version_id": str(preparation.dce_version_id),
            "scope": case.scope_json,
            "readiness": {
                "revision": readiness.revision,
                "state": readiness.state,
                "blocker_codes": sorted(readiness.blocker_codes_json),
                "warning_codes": sorted(readiness.warning_codes_json),
            },
            "entries": entries,
            "exclusions": ["private_storage", "financial_amounts", "external_submission_result"],
            "external_submission": "NOT_PERFORMED",
        }
        if command.buyer_price_release_id is not None:
            manifest["exclusions"] = [
                "private_storage",
                "private_financial_data",
                "external_submission_result",
            ]
        if origin is not None:
            manifest["schema_version"] = 3
            manifest["preparation_source"] = origin
        serialized = json.dumps(
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        manifest_sha256 = hashlib.sha256(serialized).hexdigest()
        record = SubmissionPackageRecord(
            id=uuid4(),
            tenant_id=context.tenant_id,
            preparation_package_id=preparation.id,
            case_id=preparation.case_id,
            dce_version_id=preparation.dce_version_id,
            technical_document_id=document.id,
            technical_document_version=document.version,
            financial_snapshot_id=snapshot.id if snapshot is not None else None,
            financial_snapshot_revision=(
                snapshot.aggregate_revision if snapshot is not None else None
            ),
            version=version,
            state="PRET_CONTROLE",
            manifest_sha256=manifest_sha256,
            manifest_json=manifest,
            actor_id=context.actor_id,
            membership_id=context.membership_id,
            command_id=command.command_id,
            idempotency_key=command.idempotency_key,
            correlation_id=command.correlation_id,
        )
        if origin is not None:
            _mark_c10_transaction_qualified(session, _C10_CANDIDATE_QUALIFIED)
        session.add(record)
        return HandlerOutcome(
            result_code="SUBMISSION_PACKAGE_PREPARED",
            aggregate_refs=(
                {
                    "aggregate_type": "SubmissionPackage",
                    "aggregate_id": str(record.id),
                    "aggregate_revision": record.version,
                },
            ),
            events=(
                PendingDomainEvent(
                    aggregate_type="SubmissionPackage",
                    aggregate_id=record.id,
                    aggregate_revision=record.version,
                    event_type="SubmissionPackagePrepared",
                    payload={
                        "submission_package_id": str(record.id),
                        "preparation_package_id": str(preparation.id),
                        "version": record.version,
                        "state": record.state,
                        "manifest_sha256": manifest_sha256,
                        "submission_mode": command.submission_mode,
                        "external_submission": "NOT_PERFORMED",
                    },
                ),
            ),
        )

    def _validated_enterprise_entries(
        self, *, session: Session, preparation: PreparationPackageRecord, context: CommandContext
    ) -> tuple[dict[str, object], ...]:
        proposals = list(
            session.scalars(
                sa.select(CaseCapabilityProposalRecord)
                .where(
                    CaseCapabilityProposalRecord.tenant_id == context.tenant_id,
                    CaseCapabilityProposalRecord.case_id == preparation.case_id,
                    CaseCapabilityProposalRecord.assignment_id == preparation.assignment_id,
                )
                .order_by(CaseCapabilityProposalRecord.id)
            ).all()
        )
        entries: list[dict[str, object]] = []
        for proposal in proposals:
            if proposal.validity_state != "CURRENT":
                raise CommandExecutionError("CAPABILITY_PROOF_EXPIRED")
            capability = session.scalar(
                sa.select(EnterpriseCapabilityRecord).where(
                    EnterpriseCapabilityRecord.tenant_id == context.tenant_id,
                    EnterpriseCapabilityRecord.id == proposal.capability_id,
                )
            )
            version = session.scalar(
                sa.select(EnterpriseCapabilityVersionRecord).where(
                    EnterpriseCapabilityVersionRecord.tenant_id == context.tenant_id,
                    EnterpriseCapabilityVersionRecord.id == proposal.capability_version_id,
                    EnterpriseCapabilityVersionRecord.capability_id == proposal.capability_id,
                )
            )
            if capability is None or version is None or capability.state != "ACTIVE":
                raise CommandExecutionError("CAPABILITY_PROOF_UNAUTHORIZED")
            if version.valid_from > context.received_at or (
                version.valid_until is not None and version.valid_until <= context.received_at
            ):
                raise CommandExecutionError("CAPABILITY_PROOF_EXPIRED")
            links = list(
                session.scalars(
                    sa.select(EnterpriseCapabilityProofLinkRecord)
                    .where(
                        EnterpriseCapabilityProofLinkRecord.tenant_id == context.tenant_id,
                        EnterpriseCapabilityProofLinkRecord.capability_version_id == version.id,
                    )
                    .order_by(EnterpriseCapabilityProofLinkRecord.document_id)
                ).all()
            )
            if not links:
                raise CommandExecutionError("CAPABILITY_PROOF_MISSING")
            proof_documents: list[dict[str, object]] = []
            for link in links:
                document = session.scalar(
                    sa.select(EnterpriseDocumentRecord).where(
                        EnterpriseDocumentRecord.tenant_id == context.tenant_id,
                        EnterpriseDocumentRecord.id == link.document_id,
                    )
                )
                if document is None or document.company_id != capability.company_id:
                    raise CommandExecutionError("CAPABILITY_PROOF_UNAUTHORIZED")
                if (
                    current_document_verification_status(
                        session, tenant_id=context.tenant_id, document_id=document.id
                    )
                    != "VALIDATED"
                ):
                    raise CommandExecutionError("CAPABILITY_PROOF_UNAUTHORIZED")
                if document.expires_at is not None and document.expires_at <= context.received_at:
                    raise CommandExecutionError("CAPABILITY_PROOF_EXPIRED")
                proof_documents.append(
                    {
                        "document_id": str(document.id),
                        "document_kind": document.document_kind,
                        "document_label": document.document_label,
                        "sha256": document.sha256,
                        "expires_at": document.expires_at.isoformat()
                        if document.expires_at is not None
                        else None,
                    }
                )
            entries.append(
                {
                    "kind": "ENTERPRISE_CAPABILITY",
                    "capability_id": str(capability.id),
                    "capability_kind": capability.capability_kind,
                    "name": capability.name,
                    "summary": capability.summary,
                    "version_id": str(version.id),
                    "version_number": version.version_number,
                    "title": version.title,
                    "description": version.description,
                    "usage_scope": version.usage_scope,
                    "proof_documents": proof_documents,
                }
            )
        return tuple(entries)


class AuthorizeSubmissionPackageHandler:
    """Append a Patron P5 authorization without mutating the immutable package."""

    def __init__(
        self,
        *,
        decision_gate_reader: SubmissionDecisionGateReader | None = None,
        preparation_source_reader: SubmissionPreparationSourceReader | None = None,
    ) -> None:
        self._decision_gate_reader = decision_gate_reader
        self._preparation_source_reader = preparation_source_reader

    def execute(
        self,
        *,
        session: Session,
        command: AuthorizeSubmissionPackageCommand,
        context: CommandContext,
    ) -> HandlerOutcome:
        if (
            context.actor_kind
            not in {ActorKind.PATRON_ADMIN.value, ActorKind.PATRON_DELEGATE.value}
            or context.membership_id is None
        ):
            raise CommandExecutionError("SUBMISSION_PATRON_REQUIRED")
        package = session.scalar(
            sa.select(SubmissionPackageRecord)
            .where(
                SubmissionPackageRecord.tenant_id == context.tenant_id,
                SubmissionPackageRecord.id == command.submission_package_id,
            )
            .with_for_update()
        )
        if package is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        if package.version != command.expected_package_version:
            raise CommandExecutionError("VERSION_CONFLICT")
        manifest_bytes = json.dumps(
            package.manifest_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        if hashlib.sha256(manifest_bytes).hexdigest() != package.manifest_sha256:
            raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
        price_files = manifest_price_files(session=session, package=package)
        if price_files and command.expected_manifest_sha256 is None:
            raise CommandExecutionError("PRICE_MANIFEST_SHA256_REQUIRED")
        preparation_source = package.manifest_json.get("preparation_source")
        if command.expected_manifest_sha256 is not None and (
            command.expected_manifest_sha256 != package.manifest_sha256
        ):
            raise CommandExecutionError("SUBMISSION_MANIFEST_HASH_MISMATCH")
        if preparation_source is not None:
            if command.expected_manifest_sha256 is None:
                raise CommandExecutionError("C10_SUBMISSION_MANIFEST_SHA256_REQUIRED")
            if self._preparation_source_reader is None or not isinstance(preparation_source, dict):
                raise CommandExecutionError("C10_SUBMISSION_AUTHORIZATION_NOT_QUALIFIED")
            try:
                current_origin = self._preparation_source_reader.read(
                    session=session,
                    preparation_package_id=package.preparation_package_id,
                    source=preparation_source,
                    context=context,
                )
            except CommandExecutionError as error:
                raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN") from error
            if current_origin is None or current_origin != preparation_source:
                raise CommandExecutionError("PREPARATION_SOURCE_UNKNOWN")
        existing = session.scalar(
            sa.select(SubmissionPackageAuthorizationRecord).where(
                SubmissionPackageAuthorizationRecord.tenant_id == context.tenant_id,
                SubmissionPackageAuthorizationRecord.submission_package_id == package.id,
                SubmissionPackageAuthorizationRecord.package_version == package.version,
            )
        )
        if existing is not None:
            raise CommandExecutionError("SUBMISSION_PACKAGE_ALREADY_AUTHORIZED")
        _assert_decision_gate(
            reader=self._decision_gate_reader,
            session=session,
            tenant_id=UUID(str(context.tenant_id)),
            case_id=package.case_id,
        )
        authorization = SubmissionPackageAuthorizationRecord(
            id=command.authorization_id,
            tenant_id=context.tenant_id,
            submission_package_id=package.id,
            package_version=package.version,
            manifest_sha256=package.manifest_sha256,
            state="AUTHORIZED",
            rationale=command.rationale.strip(),
            actor_id=context.actor_id,
            membership_id=context.membership_id,
            command_id=command.command_id,
            idempotency_key=command.idempotency_key,
            correlation_id=command.correlation_id,
        )
        if preparation_source is not None:
            _mark_c10_transaction_qualified(session, _C10_P5_QUALIFIED)
        session.add(authorization)
        return HandlerOutcome(
            result_code="SUBMISSION_PACKAGE_AUTHORIZED",
            aggregate_refs=(
                {
                    "aggregate_type": "SubmissionPackageAuthorization",
                    "aggregate_id": str(authorization.id),
                    "aggregate_revision": 1,
                },
            ),
            events=(
                PendingDomainEvent(
                    aggregate_type="SubmissionPackageAuthorization",
                    aggregate_id=authorization.id,
                    aggregate_revision=1,
                    event_type="SubmissionPackageAuthorized",
                    payload={
                        "authorization_id": str(authorization.id),
                        "submission_package_id": str(package.id),
                        "package_version": package.version,
                        "manifest_sha256": package.manifest_sha256,
                        "state": "AUTHORIZED",
                        "external_submission": "NOT_PERFORMED",
                    },
                ),
            ),
        )


def submission_handlers(
    *,
    decision_gate_reader: SubmissionDecisionGateReader | None = None,
    preparation_source_reader: SubmissionPreparationSourceReader | None = None,
) -> dict[str, CommandHandler]:
    handler = PrepareSubmissionPackageHandler(
        decision_gate_reader=decision_gate_reader,
        preparation_source_reader=preparation_source_reader,
    )
    authorization_handler = AuthorizeSubmissionPackageHandler(
        decision_gate_reader=decision_gate_reader,
        preparation_source_reader=preparation_source_reader,
    )
    return {
        PrepareSubmissionPackageCommand.command_type: handler,
        AuthorizeSubmissionPackageCommand.command_type: authorization_handler,
    }


def _assert_decision_gate(
    *,
    reader: SubmissionDecisionGateReader | None,
    session: Session,
    tenant_id: UUID,
    case_id: UUID,
) -> None:
    if reader is None:
        raise CommandExecutionError("DECISION_GATE_NOT_CONFIGURED")
    snapshot = reader.read(session=session, tenant_id=tenant_id, case_id=case_id)
    if snapshot is None:
        raise CommandExecutionError("DECISION_GATE_NOT_AVAILABLE")
    if not evaluate_submission_gate(snapshot).can_submit:
        raise CommandExecutionError("DECISION_SUBMISSION_BLOCKED")

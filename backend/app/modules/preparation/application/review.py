from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from types import SimpleNamespace
from typing import Protocol, cast
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from app.modules.enterprise.infrastructure.document_verification import (
    document_verification_status_expression,
)
from app.modules.enterprise.infrastructure.models import (
    EnterpriseCapabilityRecord,
    EnterpriseCapabilityVersionRecord,
    EnterpriseDocumentRecord,
    EnterpriseDocumentUploadRecord,
)
from app.modules.membership.infrastructure.records import CaseAssignmentRecord
from app.modules.preparation.application.document_content import (
    ResponsePlanDraftItem,
    build_response_plan_draft,
)
from app.modules.preparation.application.plan_commands import (
    CreatePreparationResponsePlanCommand,
)
from app.modules.preparation.application.ports import (
    PreparationPrivateSourceDigestReader,
    PreparationResponsePlanFact,
    PreparationResponsePlanSourceReader,
)
from app.modules.preparation.application.review_commands import (
    AddPreparationCorrectionCommand,
    CreateTechnicalResponseDraftCommand,
    CreateWorkingTechnicalResponseDraftCommand,
    DecidePreparationReviewCommand,
    RequestPreparationReviewCommand,
)
from app.modules.preparation.infrastructure.models import (
    GeneratedTechnicalDocumentRecord,
    PreparationPackageRecord,
    PreparationResponsePlanRecord,
    PreparationReviewCorrectionRecord,
    PreparationReviewRecord,
    TechnicalResponseDraftRecord,
)
from app.platform.events.dispatcher import (
    CommandContext,
    CommandDispatcher,
    CommandExecutionError,
    DispatchResult,
    HandlerOutcome,
    PendingDomainEvent,
)
from app.platform.security.authorization import (
    AuthorizationPolicyPort,
    AuthorizationRequest,
    AuthorizationResource,
)
from app.platform.security.capabilities import Capability
from app.platform.security.context import ActorContext, ActorKind, DataClassification
from app.platform.storage.ports import GeneratedDocumentStorage

_MAX_RESPONSE_PLAN_SOURCE_BYTES = 150_000_000
_MAX_RESPONSE_DRAFT_BYTES = 100_000
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_REVIEW_COMMANDS = frozenset(
    {
        "RequestPreparationReview",
        "DecidePreparationReview",
        "AddPreparationCorrection",
        "CreatePreparationResponsePlan",
        "CreateTechnicalResponseDraft",
        "CreateWorkingTechnicalResponseDraft",
        "CreateBuyerDocxResponseDraft",
        "CreateBuyerXlsxResponseDraft",
        "CreateWorkingBuyerXlsx",
        "RequestWorkingBuyerReview",
        "RecordWorkingBuyerReview",
    }
)
_ALLOWED_SECTION_CODES = frozenset(
    {"COVER", "UNDERSTANDING", "METHOD", "RESOURCES", "SCHEDULE", "RISKS", "SOURCES"}
)


class _ResponsePlanFields(Protocol):
    section_codes: list[str]
    source_refs: list[UUID]


class PreparationReviewService:
    """Facade that separates collaborator requests from patron review authority."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session],
        dispatcher: CommandDispatcher,
        policy: AuthorizationPolicyPort,
        storage: GeneratedDocumentStorage,
    ) -> None:
        self._session_factory = session_factory
        self._dispatcher = dispatcher
        self._policy = policy
        self._storage = storage

    def _authorize_working_dce(self, *, actor, package, now):
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.CASE_DCE_READ,
                resource=AuthorizationResource(
                    resource_type="CASE_DCE",
                    resource_id=package.dce_version_id,
                    tenant_id=package.tenant_id,
                    classification=DataClassification.INTERNAL_OPERATIONAL,
                    case_id=package.case_id,
                ),
                evaluated_at=now,
            ),
        )
        if not decision.allowed:
            raise PermissionError(decision.code)

    def execute(self, *, actor: ActorContext, command, now: datetime) -> DispatchResult:
        c10_review_request = (
            command.command_type == "RequestPreparationReview"
            and getattr(command, "target_draft_id", None) is not None
        )
        is_collaborator_write = command.command_type in {
            "CreatePreparationResponsePlan",
            "CreateTechnicalResponseDraft",
            "CreateWorkingTechnicalResponseDraft",
            "CreateBuyerDocxResponseDraft",
            "CreateBuyerXlsxResponseDraft",
            "CreateWorkingBuyerXlsx",
            "RequestWorkingBuyerReview",
        } or (command.command_type == "RequestPreparationReview" and not c10_review_request)
        is_patron_review = (
            command.command_type
            in {
                "DecidePreparationReview",
                "RecordWorkingBuyerReview",
                "AddPreparationCorrection",
            }
            or c10_review_request
        )
        if c10_review_request and actor.actor_kind not in {
            ActorKind.COLLABORATEUR,
            ActorKind.PATRON_ADMIN,
        }:
            raise PermissionError("PATRON_OR_COLLABORATOR_REQUIRED")
        if is_collaborator_write and actor.actor_kind is not ActorKind.COLLABORATEUR:
            raise PermissionError("COLLABORATOR_REQUIRED")
        if (
            is_patron_review
            and not c10_review_request
            and actor.actor_kind is not ActorKind.PATRON_ADMIN
        ):
            raise PermissionError("PATRON_REQUIRED")
        package = self._resolve_package(actor=actor, command=command)
        if package is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        if command.command_type in {
            "CreateWorkingBuyerXlsx",
            "RequestWorkingBuyerReview",
            "RecordWorkingBuyerReview",
        }:
            self._authorize_working_dce(actor=actor, package=package, now=now)
        capability = (
            Capability.PREPARATION_REVIEW_REQUEST
            if command.command_type in {"RequestPreparationReview", "RequestWorkingBuyerReview"}
            and actor.actor_kind is ActorKind.COLLABORATEUR
            else Capability.PREPARATION_REVIEW_DECIDE
            if command.command_type == "RequestPreparationReview"
            else Capability.PREPARATION_DOCUMENT_WRITE
            if command.command_type
            in {
                "CreateTechnicalResponseDraft",
                "CreateWorkingTechnicalResponseDraft",
                "CreatePreparationResponsePlan",
                "CreateBuyerDocxResponseDraft",
                "CreateBuyerXlsxResponseDraft",
                "CreateWorkingBuyerXlsx",
            }
            else Capability.PREPARATION_REVIEW_DECIDE
        )
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=capability,
                resource=AuthorizationResource(
                    resource_type="PREPARATION_PACKAGE",
                    resource_id=package.id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.INTERNAL_OPERATIONAL,
                    case_id=package.case_id,
                ),
                mfa_required=command.command_type
                in {
                    "CreateWorkingBuyerXlsx",
                    "RequestWorkingBuyerReview",
                    "RecordWorkingBuyerReview",
                },
                evaluated_at=now,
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
                case_id=package.case_id,
                correlation_id=actor.correlation_id,
            ),
        )

    def read_reviews(
        self, *, actor: ActorContext, package_id: UUID, now: datetime
    ) -> tuple[tuple[PreparationReviewRecord, tuple[PreparationReviewCorrectionRecord, ...]], ...]:
        """Read latest review revisions for a patron-owned preparation package."""
        if actor.actor_kind not in {ActorKind.PATRON_ADMIN, ActorKind.PATRON_DELEGATE}:
            raise PermissionError("PATRON_REQUIRED")
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            decision = self._policy.authorize(
                context=actor,
                request=AuthorizationRequest(
                    action=Capability.PREPARATION_REVIEW_DECIDE,
                    resource=AuthorizationResource(
                        resource_type="PREPARATION_PACKAGE",
                        resource_id=package.id,
                        tenant_id=actor.tenant_id,
                        classification=DataClassification.INTERNAL_OPERATIONAL,
                        case_id=package.case_id,
                    ),
                    evaluated_at=now,
                ),
            )
            if not decision.allowed:
                raise PermissionError(decision.code)
            records = list(
                session.scalars(
                    sa.select(PreparationReviewRecord)
                    .where(
                        PreparationReviewRecord.tenant_id == actor.tenant_id,
                        PreparationReviewRecord.package_id == package.id,
                    )
                    .order_by(PreparationReviewRecord.review_id, PreparationReviewRecord.revision)
                ).all()
            )
            latest: dict[UUID, PreparationReviewRecord] = {}
            for record in records:
                latest[record.review_id] = record
            if not latest:
                return ()
            corrections = list(
                session.scalars(
                    sa.select(PreparationReviewCorrectionRecord).where(
                        PreparationReviewCorrectionRecord.tenant_id == actor.tenant_id,
                        PreparationReviewCorrectionRecord.review_id.in_(latest),
                    )
                ).all()
            )
            corrections_by_review: dict[UUID, list[PreparationReviewCorrectionRecord]] = {}
            for correction in corrections:
                if correction.review_id in latest:
                    corrections_by_review.setdefault(correction.review_id, []).append(correction)
            return tuple(
                (record, tuple(corrections_by_review.get(review_id, [])))
                for review_id, record in latest.items()
            )

    def read_response_drafts(
        self, *, actor: ActorContext, package_id: UUID, now: datetime
    ) -> tuple[TechnicalResponseDraftRecord, ...]:
        """Read versioned non-financial drafts for a patron review."""
        if actor.actor_kind not in {ActorKind.PATRON_ADMIN, ActorKind.PATRON_DELEGATE}:
            raise PermissionError("PATRON_REQUIRED")
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            decision = self._policy.authorize(
                context=actor,
                request=AuthorizationRequest(
                    action=Capability.PREPARATION_REVIEW_DECIDE,
                    resource=AuthorizationResource(
                        resource_type="PREPARATION_PACKAGE",
                        resource_id=package.id,
                        tenant_id=actor.tenant_id,
                        classification=DataClassification.INTERNAL_OPERATIONAL,
                        case_id=package.case_id,
                    ),
                    evaluated_at=now,
                ),
            )
            if not decision.allowed:
                raise PermissionError(decision.code)
            return tuple(
                session.scalars(
                    sa.select(TechnicalResponseDraftRecord)
                    .where(
                        TechnicalResponseDraftRecord.tenant_id == actor.tenant_id,
                        TechnicalResponseDraftRecord.package_id == package.id,
                    )
                    .order_by(
                        TechnicalResponseDraftRecord.draft_id,
                        TechnicalResponseDraftRecord.version,
                    )
                ).all()
            )

    def read_response_drafts_package_revision(
        self, *, actor: ActorContext, package_id: UUID, now: datetime
    ) -> int:
        self.read_response_drafts(actor=actor, package_id=package_id, now=now)
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            return package.aggregate_revision

    def read_response_draft_bytes(
        self, *, actor: ActorContext, package_id: UUID, draft_id: UUID, version: int, now: datetime
    ):
        drafts = self.read_response_drafts(actor=actor, package_id=package_id, now=now)
        draft = next((d for d in drafts if d.draft_id == draft_id and d.version == version), None)
        if draft is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        from app.modules.preparation.infrastructure.response_artifact import read_response_artifact

        with self._session_factory() as session:
            content, _ = read_response_artifact(self._storage, draft, session=session)
        return draft, content

    def read_working_buyer(self, *, actor, package_id, now, download=None):
        if actor.actor_kind is ActorKind.COLLABORATEUR:
            self.read_response_plans(actor=actor, package_id=package_id, now=now)
        else:
            self.read_response_drafts(actor=actor, package_id=package_id, now=now)
        from dataclasses import asdict

        from app.modules.preparation.infrastructure.buyer_docx_sources import load_buyer_template
        from app.modules.preparation.infrastructure.buyer_xlsx import MIME, inspect_template
        from app.modules.preparation.infrastructure.working_buyer_sources import (
            canonical,
            digest,
            read_working_bytes,
            source_context,
            working_rows,
        )

        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            self._authorize_working_dce(actor=actor, package=package, now=now)
            current = source_context(session, package, require_current=False)
            rows = working_rows(session, actor.tenant_id, package_id)
            if download is not None:
                row = next((r for r in rows if (r.draft_id, r.version) == download), None)
                if row is None:
                    raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
                return read_working_bytes(self._storage, row)[0]
            templates = []
            for doc in current["documents"]:
                if doc["media_type"] != MIME or current.get("current") is False:
                    continue
                reference = {
                    "document_id": doc["document_id"],
                    "sha256": doc["sha256"],
                    "dce_version_id": current["dce_version_id"],
                }
                try:
                    raw = load_buyer_template(
                        session,
                        tenant_id=actor.tenant_id,
                        package=package,
                        reference=reference,
                        storage=self._storage,
                        content_format="XLSX",
                    )
                    templates.append(
                        {
                            "reference": reference,
                            "filename": doc["filename"],
                            "regions": [asdict(r) for r in inspect_template(raw)],
                            "state": "INSPECTED",
                        }
                    )
                except (CommandExecutionError, ValueError):
                    templates.append(
                        {
                            "reference": reference,
                            "filename": doc["filename"],
                            "regions": [],
                            "state": "REVIEW_REQUIRED",
                        }
                    )
            return {
                "package_id": str(package_id),
                "package_revision": package.aggregate_revision,
                "source_context": current,
                "source_context_sha256": digest(canonical(current)),
                "non_releaseable": True,
                "templates": templates,
                "history": [
                    {
                        "command_id": str(r.command_id),
                        "draft_id": str(r.draft_id),
                        "version": r.version,
                        "revision": r.revision,
                        "state": r.state,
                        "content_sha256": r.content_sha256,
                        "source_context_sha256": r.source_context_sha256,
                        "context_state": "CURRENT"
                        if r.source_context == canonical(current)
                        else "STALE",
                        "review_note": r.review_note,
                        "authoring": r.authoring_json,
                        "source_context": json.loads(r.source_context),
                        "content": read_working_bytes(self._storage, r)[1],
                    }
                    for r in rows
                ],
            }

    def read_buyer_docx_inputs(
        self,
        *,
        actor: ActorContext,
        package_id: UUID,
        source_response,
        now: datetime,
        content_format="DOCX",
    ):
        self.read_response_plans(actor=actor, package_id=package_id, now=now)
        from app.modules.preparation.infrastructure.buyer_docx_sources import (
            inspect_buyer_docx_inputs,
        )

        with self._session_factory() as session:
            return inspect_buyer_docx_inputs(
                session,
                tenant_id=actor.tenant_id,
                package_id=package_id,
                source_response=source_response,
                storage=self._storage,
                content_format=content_format,
            )

    def read_verified_response_drafts(
        self, *, actor: ActorContext, package_id: UUID, now: datetime
    ) -> tuple[tuple[TechnicalResponseDraftRecord, str], ...]:
        result = []
        for draft in self.read_response_drafts(actor=actor, package_id=package_id, now=now):
            try:
                from app.modules.preparation.infrastructure.response_artifact import (
                    read_response_artifact,
                )

                with self._session_factory() as session:
                    content, text = read_response_artifact(self._storage, draft, session=session)
            except Exception as error:
                raise PermissionError("RESPONSE_DRAFT_UNKNOWN") from error
            if hashlib.sha256(content).hexdigest() != draft.content_sha256:
                raise PermissionError("RESPONSE_DRAFT_UNKNOWN")
            result.append((draft, text))
        return tuple(result)

    def read_response_coverage(self, *, actor, package_id, selection, now):
        if actor.actor_kind is ActorKind.COLLABORATEUR:
            self.read_response_plans(actor=actor, package_id=package_id, now=now)
        else:
            self.read_response_drafts(actor=actor, package_id=package_id, now=now)
        from app.modules.preparation.infrastructure.response_coverage import read_response_coverage

        with self._session_factory() as session:
            return read_response_coverage(
                session,
                tenant_id=actor.tenant_id,
                package_id=package_id,
                selection=selection,
                storage=self._storage,
            )

    def read_response_plans(
        self, *, actor: ActorContext, package_id: UUID, now: datetime
    ) -> tuple[PreparationResponsePlanRecord, ...]:
        if actor.actor_kind is not ActorKind.COLLABORATEUR or actor.membership_id is None:
            raise PermissionError("COLLABORATOR_REQUIRED")
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == package_id,
                )
            )
            if package is None:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            assignment = session.scalar(
                sa.select(CaseAssignmentRecord).where(
                    CaseAssignmentRecord.tenant_id == actor.tenant_id,
                    CaseAssignmentRecord.id == package.assignment_id,
                    CaseAssignmentRecord.case_id == package.case_id,
                    CaseAssignmentRecord.membership_id == actor.membership_id,
                    CaseAssignmentRecord.state == "ACTIVE",
                    CaseAssignmentRecord.starts_at <= now,
                    sa.or_(
                        CaseAssignmentRecord.ends_at.is_(None), CaseAssignmentRecord.ends_at > now
                    ),
                )
            )
            if (
                assignment is None
                or Capability.PREPARATION_DOCUMENT_WRITE.value not in assignment.scope_actions_json
            ):
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            decision = self._policy.authorize(
                context=actor,
                request=AuthorizationRequest(
                    action=Capability.PREPARATION_DOCUMENT_WRITE,
                    resource=AuthorizationResource(
                        resource_type="PREPARATION_PACKAGE",
                        resource_id=package.id,
                        tenant_id=actor.tenant_id,
                        classification=DataClassification.INTERNAL_OPERATIONAL,
                        case_id=package.case_id,
                    ),
                    evaluated_at=now,
                ),
            )
            if not decision.allowed:
                raise PermissionError(decision.code)
            return tuple(
                session.scalars(
                    sa.select(PreparationResponsePlanRecord)
                    .where(
                        PreparationResponsePlanRecord.tenant_id == actor.tenant_id,
                        PreparationResponsePlanRecord.package_id == package.id,
                    )
                    .order_by(
                        PreparationResponsePlanRecord.plan_id,
                        PreparationResponsePlanRecord.version,
                    )
                ).all()
            )

    def _resolve_package(self, *, actor: ActorContext, command) -> PreparationPackageRecord | None:
        with self._session_factory() as session:
            package = session.scalar(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id,
                    PreparationPackageRecord.id == command.package_id,
                )
            )
            if package is None:
                return None
            if actor.actor_kind is ActorKind.PATRON_ADMIN:
                return package
            assignment = session.scalar(
                sa.select(CaseAssignmentRecord).where(
                    CaseAssignmentRecord.tenant_id == actor.tenant_id,
                    CaseAssignmentRecord.id == package.assignment_id,
                    CaseAssignmentRecord.case_id == package.case_id,
                    CaseAssignmentRecord.membership_id == actor.membership_id,
                    CaseAssignmentRecord.state == "ACTIVE",
                )
            )
            if (
                assignment is None
                or Capability.WORK_TASK_WRITE.value not in assignment.scope_actions_json
            ):
                return None
            return package


class PreparationReviewHandler:
    """Own immutable review transitions, corrections and draft versions."""

    def __init__(
        self,
        *,
        storage: GeneratedDocumentStorage,
        source_reader: PreparationResponsePlanSourceReader | None = None,
        source_storage: PreparationPrivateSourceDigestReader | None = None,
    ) -> None:
        self._storage = storage
        self._source_reader = source_reader
        self._source_storage = source_storage

    def read_final_response_coverage(self, *, session, context, package_id, selection):
        from app.modules.preparation.infrastructure.response_coverage import read_response_coverage

        return read_response_coverage(
            session,
            tenant_id=context.tenant_id,
            package_id=package_id,
            selection=selection,
            storage=self._storage,
        )

    def read_source_document_bytes(self, *, storage_key: str, max_bytes: int) -> bytes:
        if self._source_storage is None:
            raise CommandExecutionError("ANNEX_SOURCE_UNKNOWN")
        try:
            return self._source_storage.read_verified_bytes(
                storage_key=storage_key, max_bytes=max_bytes
            )
        except (OSError, ValueError) as error:
            raise CommandExecutionError("ANNEX_SOURCE_UNKNOWN") from error

    def execute(self, *, session: Session, command, context: CommandContext) -> HandlerOutcome:
        if command.command_type in {
            "CreateWorkingBuyerXlsx",
            "RequestWorkingBuyerReview",
            "RecordWorkingBuyerReview",
        }:
            from app.modules.preparation.application.working_buyer_handler import (
                WorkingBuyerResponseHandler,
            )

            return WorkingBuyerResponseHandler(self).execute(
                session=session, command=command, context=context
            )
        if command.command_type in {"CreateBuyerDocxResponseDraft", "CreateBuyerXlsxResponseDraft"}:
            from app.modules.preparation.application.buyer_docx_handler import (
                BuyerDocxResponseDraftHandler,
            )

            return BuyerDocxResponseDraftHandler(
                self,
                content_format="XLSX"
                if command.command_type == "CreateBuyerXlsxResponseDraft"
                else "DOCX",
            ).execute(session=session, command=command, context=context)
        if command.command_type == "RequestPreparationReview":
            return self._request(session=session, command=command, context=context)
        if command.command_type == "DecidePreparationReview":
            return self._decide(session=session, command=command, context=context)
        if command.command_type == "AddPreparationCorrection":
            return self._correction(session=session, command=command, context=context)
        if command.command_type == "CreatePreparationResponsePlan":
            return self._response_plan(session=session, command=command, context=context)
        if command.command_type in {
            "CreateTechnicalResponseDraft",
            "CreateWorkingTechnicalResponseDraft",
        }:
            return self._draft(session=session, command=command, context=context)
        raise CommandExecutionError(
            f"unsupported preparation review command: {command.command_type}"
        )

    def _response_plan(
        self,
        *,
        session: Session,
        command: CreatePreparationResponsePlanCommand,
        context: CommandContext,
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.COLLABORATEUR.value or context.membership_id is None:
            raise CommandExecutionError("COLLABORATOR_REQUIRED")
        package = self._package(session=session, context=context, package_id=command.package_id)
        if package.aggregate_revision != command.expected_package_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        existing_plan_id = session.scalar(
            sa.select(PreparationResponsePlanRecord.plan_id)
            .where(
                PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                PreparationResponsePlanRecord.package_id == package.id,
            )
            .limit(1)
        )
        if existing_plan_id is not None and existing_plan_id != command.plan_id:
            raise CommandExecutionError("VERSION_CONFLICT")
        assignment = session.scalar(
            sa.select(CaseAssignmentRecord).where(
                CaseAssignmentRecord.tenant_id == context.tenant_id,
                CaseAssignmentRecord.id == package.assignment_id,
                CaseAssignmentRecord.case_id == package.case_id,
                CaseAssignmentRecord.membership_id == context.membership_id,
                CaseAssignmentRecord.state == "ACTIVE",
                CaseAssignmentRecord.starts_at <= context.received_at,
                sa.or_(
                    CaseAssignmentRecord.ends_at.is_(None),
                    CaseAssignmentRecord.ends_at > context.received_at,
                ),
            )
        )
        if (
            assignment is None
            or Capability.PREPARATION_DOCUMENT_WRITE.value not in assignment.scope_actions_json
        ):
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        requirement_ids = {item.requirement_id for item in command.items}
        proposal_ids = {
            item.source_proposal_id for item in command.items if item.source_proposal_id is not None
        }
        if self._source_reader is None:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        distinguished = command.source_model_version == 2 or any(
            i.source_kind == "DCE_REQUIREMENT" for i in command.items
        )
        source_kinds: dict[UUID, str] = {i.requirement_id: i.source_kind for i in command.items}
        sources = self._source_reader.read(
            session=session,
            tenant_id=package.tenant_id,
            case_id=package.case_id,
            assignment_id=package.assignment_id,
            dce_version_id=package.dce_version_id,
            requirement_ids=requirement_ids,
            proposal_ids=proposal_ids,
            evaluated_at=context.received_at,
            **({"source_kinds": source_kinds} if distinguished else {}),
        )
        if not sources.dce_current:
            raise CommandExecutionError("VERSION_CONFLICT")
        if len(sources.requirement_states) != len(requirement_ids):
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        if len(sources.facts) != len(proposal_ids):
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")

        items: list[dict[str, object]] = []
        source_manifest_by_proposal: dict[UUID, dict[str, object]] = {}
        for item in command.items:
            requirement_state = sources.requirement_states[item.requirement_id]
            fact = (
                sources.facts.get(item.source_proposal_id)
                if item.source_proposal_id is not None
                else None
            )
            source_version_id = None
            source_validity_state = "UNKNOWN"
            source_state = "UNKNOWN"
            if item.source_kind == "ENTERPRISE_PROPOSAL" and item.source_proposal_id is not None:
                if fact is None:
                    raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
                if fact.requirement_id != item.requirement_id or fact.task_id is not None:
                    raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
                if fact.validity_state == "EXPIRED" or fact.evidence_state == "EXPIRED":
                    raise CommandExecutionError("REUSABLE_FACT_EXPIRED")
                source_validity_state = fact.validity_state
                source_state = fact.evidence_state
                source_version_id = fact.capability_version_id
                source_manifest_by_proposal[fact.proposal_id] = {
                    "source_proposal_id": str(fact.proposal_id),
                    "source_capability_version_id": str(fact.capability_version_id),
                    "source_evidence_state": fact.evidence_state,
                    "proofs": [
                        {"document_id": str(document_id), "sha256": sha256}
                        for document_id, sha256 in fact.proof_refs
                    ],
                }
            items.append(
                {
                    "requirement_id": str(item.requirement_id),
                    "requirement_state": requirement_state,
                    "section_code": item.section_code,
                    "source_proposal_id": (str(fact.proposal_id) if fact is not None else None),
                    "source_capability_version_id": (
                        str(source_version_id) if source_version_id is not None else None
                    ),
                    "source_validity_state": source_validity_state,
                    "source_evidence_state": source_state,
                }
            )
        if distinguished:
            for source_item in items:
                key = UUID(cast(str, source_item["requirement_id"]))
                buyer = sources.buyer_sources.get(key, {})
                source_item.update(
                    source_kind=source_kinds[key],
                    buyer_source_state="CURRENT"
                    if buyer.get("source_state") == "CURRENT_SOURCE"
                    else "UNKNOWN",
                    applicability_state=buyer.get("applicability", "UNKNOWN"),
                )
        items.sort(key=lambda item: (item["requirement_id"], item["section_code"]))
        content = {
            "schema_version": 2 if distinguished else 1,
            "case_id": str(package.case_id),
            "package_id": str(package.id),
            "dce_version_id": str(package.dce_version_id),
            "items": items,
        }
        serialized = json.dumps(
            content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        source_evidence_json = [
            source_manifest_by_proposal[proposal_id]
            for proposal_id in sorted(source_manifest_by_proposal, key=str)
        ]
        if distinguished:
            source_evidence_json.extend(
                {
                    "source_kind": "DCE_REQUIREMENT",
                    "requirement_id": str(r),
                    "buyer": sources.buyer_sources.get(r, {}),
                }
                for r in sorted(requirement_ids, key=str)
            )
        source_evidence_serialized = json.dumps(
            source_evidence_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        plan_sha256 = hashlib.sha256(serialized).hexdigest()
        source_evidence_sha256 = hashlib.sha256(source_evidence_serialized).hexdigest()
        state = (
            "SOURCES_CURRENT"
            if all(
                item["requirement_state"] == "CONFIRMED"
                and (not distinguished or item["buyer_source_state"] == "CURRENT")
                and (
                    item.get("source_kind") == "DCE_REQUIREMENT"
                    or item["source_validity_state"] == "CURRENT"
                    and item["source_evidence_state"] == "CURRENT"
                )
                for item in items
            )
            else "UNKNOWN"
        )
        version = (
            session.scalar(
                sa.select(
                    sa.func.coalesce(sa.func.max(PreparationResponsePlanRecord.version), 0)
                ).where(
                    PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                    PreparationResponsePlanRecord.package_id == package.id,
                    PreparationResponsePlanRecord.plan_id == command.plan_id,
                )
            )
            + 1
        )
        session.add(
            PreparationResponsePlanRecord(
                id=command.command_id,
                tenant_id=context.tenant_id,
                plan_id=command.plan_id,
                package_id=package.id,
                dce_version_id=package.dce_version_id,
                version=version,
                state=state,
                content_json=content,
                plan_sha256=plan_sha256,
                source_evidence_json=source_evidence_json,
                source_evidence_sha256=source_evidence_sha256,
                actor_id=context.actor_id,
                membership_id=context.membership_id,
                command_id=command.command_id,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id,
            )
        )
        package.aggregate_revision += 1
        return self._outcome(
            aggregate_type="PreparationResponsePlan",
            aggregate_id=command.plan_id,
            revision=version,
            event_type="PreparationResponsePlanCreated",
            payload={
                "plan_id": str(command.plan_id),
                "package_id": str(package.id),
                "dce_version_id": str(package.dce_version_id),
                "version": version,
                "state": state,
                "plan_sha256": plan_sha256,
            },
            result_code="PREPARATION_RESPONSE_PLAN_CREATED",
        )

    def _package(
        self, *, session: Session, context: CommandContext, package_id: UUID
    ) -> PreparationPackageRecord:
        package = session.scalar(
            sa.select(PreparationPackageRecord)
            .where(
                PreparationPackageRecord.tenant_id == context.tenant_id,
                PreparationPackageRecord.id == package_id,
            )
            .with_for_update()
        )
        if package is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        return package

    def _document(
        self,
        *,
        session: Session,
        context: CommandContext,
        package: PreparationPackageRecord,
        document_id: UUID,
        version: int,
    ) -> GeneratedTechnicalDocumentRecord:
        document = session.scalar(
            sa.select(GeneratedTechnicalDocumentRecord).where(
                GeneratedTechnicalDocumentRecord.tenant_id == context.tenant_id,
                GeneratedTechnicalDocumentRecord.id == document_id,
                GeneratedTechnicalDocumentRecord.package_id == package.id,
                GeneratedTechnicalDocumentRecord.version == version,
            )
        )
        if document is None:
            raise CommandExecutionError("TARGET_VERSION_NOT_FOUND")
        return document

    def _latest_review(
        self, *, session: Session, context: CommandContext, review_id: UUID
    ) -> PreparationReviewRecord | None:
        return session.scalar(
            sa.select(PreparationReviewRecord)
            .where(
                PreparationReviewRecord.tenant_id == context.tenant_id,
                PreparationReviewRecord.review_id == review_id,
            )
            .order_by(PreparationReviewRecord.revision.desc())
            .limit(1)
            .with_for_update()
        )

    def _request(
        self, *, session: Session, command: RequestPreparationReviewCommand, context: CommandContext
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.COLLABORATEUR.value and not (
            command.target_draft_id is not None
            and context.actor_kind == ActorKind.PATRON_ADMIN.value
        ):
            raise CommandExecutionError("COLLABORATOR_REQUIRED")
        package = self._package(session=session, context=context, package_id=command.package_id)
        if package.aggregate_revision != command.expected_package_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        target_draft = None
        if command.target_draft_id is not None:
            target_draft = self._exact_response_draft(
                session=session,
                context=context,
                package=package,
                draft_id=command.target_draft_id,
                version=command.target_draft_version,
                expected_sha256=command.target_content_sha256,
            )
            target_document_id = target_draft.source_document_id
            target_document = session.scalar(
                sa.select(GeneratedTechnicalDocumentRecord).where(
                    GeneratedTechnicalDocumentRecord.tenant_id == context.tenant_id,
                    GeneratedTechnicalDocumentRecord.package_id == package.id,
                    GeneratedTechnicalDocumentRecord.id == target_document_id,
                )
            )
            if target_document is None:
                raise CommandExecutionError("TARGET_VERSION_NOT_FOUND")
            target_version = target_document.version
        else:
            if command.target_document_id is None or command.target_version is None:
                raise CommandExecutionError("REVIEW_TARGET_INCOMPLETE")
            target_document = self._document(
                session=session,
                context=context,
                package=package,
                document_id=command.target_document_id,
                version=command.target_version,
            )
            target_document_id = target_document.id
            target_version = target_document.version
        if target_draft is not None:
            existing_target_review = session.scalar(
                sa.select(PreparationReviewRecord.review_id)
                .where(
                    PreparationReviewRecord.tenant_id == context.tenant_id,
                    PreparationReviewRecord.package_id == package.id,
                    PreparationReviewRecord.target_draft_id == target_draft.draft_id,
                    PreparationReviewRecord.target_draft_version == target_draft.version,
                    PreparationReviewRecord.target_content_sha256 == target_draft.content_sha256,
                )
                .limit(1)
            )
            if existing_target_review is not None:
                raise CommandExecutionError("REVIEW_ALREADY_EXISTS")
        if (
            self._latest_review(session=session, context=context, review_id=command.review_id)
            is not None
        ):
            raise CommandExecutionError("REVIEW_ALREADY_EXISTS")
        review = PreparationReviewRecord(
            id=command.command_id,
            tenant_id=context.tenant_id,
            review_id=command.review_id,
            package_id=package.id,
            target_document_id=target_document_id,
            target_version=target_version,
            target_draft_id=target_draft.draft_id if target_draft else None,
            target_draft_version=target_draft.version if target_draft else None,
            target_content_sha256=target_draft.content_sha256 if target_draft else None,
            revision=1,
            state="REQUESTED",
            decision_code=None,
            decision_note=None,
            actor_id=context.actor_id,
            membership_id=context.membership_id,
            command_id=command.command_id,
            idempotency_key=command.idempotency_key,
            correlation_id=command.correlation_id,
        )
        session.add(review)
        package.aggregate_revision += 1
        package.state = "A_REVIEW"
        return self._outcome(
            aggregate_type="PreparationReview",
            aggregate_id=command.review_id,
            revision=1,
            event_type="PreparationReviewRequested",
            payload={
                "review_id": str(command.review_id),
                "target_document_id": str(target_document_id),
                "target_version": target_version,
                "target_draft_id": str(target_draft.draft_id) if target_draft else None,
                "target_draft_version": target_draft.version if target_draft else None,
                "target_content_sha256": target_draft.content_sha256 if target_draft else None,
                "state": "REQUESTED",
            },
            result_code="PREPARATION_REVIEW_REQUESTED",
        )

    def _exact_response_draft(
        self,
        *,
        session: Session,
        context: CommandContext,
        package: PreparationPackageRecord,
        draft_id: UUID,
        version: int | None,
        expected_sha256: str | None,
    ) -> TechnicalResponseDraftRecord:
        if version is None or expected_sha256 is None or not _SHA256_RE.fullmatch(expected_sha256):
            raise CommandExecutionError("RESPONSE_DRAFT_UNKNOWN")
        draft = session.scalar(
            sa.select(TechnicalResponseDraftRecord).where(
                TechnicalResponseDraftRecord.tenant_id == context.tenant_id,
                TechnicalResponseDraftRecord.package_id == package.id,
                TechnicalResponseDraftRecord.draft_id == draft_id,
                TechnicalResponseDraftRecord.version == version,
            )
        )
        latest_version = session.scalar(
            sa.select(sa.func.max(TechnicalResponseDraftRecord.version)).where(
                TechnicalResponseDraftRecord.tenant_id == context.tenant_id,
                TechnicalResponseDraftRecord.package_id == package.id,
                TechnicalResponseDraftRecord.draft_id == draft_id,
            )
        )
        if draft is not None and draft.storage_key.startswith("technical-response-work-drafts/"):
            raise CommandExecutionError("WORKING_DRAFT_NOT_ADMISSIBLE")
        if (
            draft is None
            or latest_version != version
            or draft.response_plan_id is None
            or draft.content_sha256 != expected_sha256
        ):
            raise CommandExecutionError("RESPONSE_DRAFT_UNKNOWN")
        plan = session.scalar(
            sa.select(PreparationResponsePlanRecord).where(
                PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                PreparationResponsePlanRecord.package_id == package.id,
                PreparationResponsePlanRecord.plan_id == draft.response_plan_id,
                PreparationResponsePlanRecord.version == draft.response_plan_version,
                PreparationResponsePlanRecord.state == "SOURCES_CURRENT",
                PreparationResponsePlanRecord.dce_version_id == package.dce_version_id,
            )
        )
        latest_plan_version = session.scalar(
            sa.select(sa.func.max(PreparationResponsePlanRecord.version)).where(
                PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                PreparationResponsePlanRecord.package_id == package.id,
            )
        )
        if plan is None or latest_plan_version != plan.version:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        try:
            from app.modules.preparation.infrastructure.response_artifact import (
                read_response_artifact,
            )

            content, decoded = read_response_artifact(self._storage, draft, session=session)
        except Exception as error:
            raise CommandExecutionError("RESPONSE_DRAFT_UNKNOWN") from error
        if hashlib.sha256(content).hexdigest() != expected_sha256:
            raise CommandExecutionError("RESPONSE_DRAFT_UNKNOWN")
        from app.modules.preparation.infrastructure.contribution_sources import (
            validate_contribution_sources,
        )

        if getattr(draft, "content_format", "MARKDOWN") in {"DOCX", "XLSX"}:
            from app.modules.preparation.infrastructure.buyer_docx_sources import (
                validate_buyer_docx_sources,
            )

            validate_buyer_docx_sources(
                session,
                tenant_id=context.tenant_id,
                package=package,
                draft=draft,
                storage=self._storage,
            )
        else:
            validate_contribution_sources(
                session,
                tenant_id=context.tenant_id,
                case_id=package.case_id,
                dce_version_id=package.dce_version_id,
                content=decoded,
            )
        from app.modules.preparation.infrastructure.contribution_sources import (
            CONTRIBUTION_SOURCE_PREFIX,
        )

        if (
            getattr(draft, "content_format", "MARKDOWN") in {"DOCX", "XLSX"}
            or CONTRIBUTION_SOURCE_PREFIX in decoded
        ):
            current_plan, facts = self.current_response_plan(
                session=session, package=package, command=None, context=context
            )
            self.reread_response_plan_sources(
                session=session, plan=current_plan, source_facts=facts, tenant_id=package.tenant_id
            )
        return draft

    def _decide(
        self, *, session: Session, command: DecidePreparationReviewCommand, context: CommandContext
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.PATRON_ADMIN.value:
            raise CommandExecutionError("PATRON_REQUIRED")
        package = self._package(session=session, context=context, package_id=command.package_id)
        latest = self._latest_review(session=session, context=context, review_id=command.review_id)
        if (
            latest is None
            or latest.package_id != package.id
            or (
                command.target_document_id is not None
                and latest.target_document_id != command.target_document_id
            )
            or (
                latest.target_draft_id is not None
                and (
                    latest.target_draft_id != command.target_draft_id
                    or latest.target_draft_version != command.target_draft_version
                    or latest.target_content_sha256 != command.target_content_sha256
                )
            )
        ):
            raise CommandExecutionError("REVIEW_NOT_FOUND")
        if latest.target_draft_id is not None:
            self._exact_response_draft(
                session=session,
                context=context,
                package=package,
                draft_id=latest.target_draft_id,
                version=latest.target_draft_version,
                expected_sha256=latest.target_content_sha256,
            )
        if latest.revision != command.expected_review_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        if latest.state not in {"REQUESTED", "RETURNED_WITH_CORRECTIONS"}:
            raise CommandExecutionError("REVIEW_STATE_INVALID")
        state = {
            "ACCEPTED": "ACCEPTED",
            "CORRECTIONS_REQUIRED": "RETURNED_WITH_CORRECTIONS",
            "REJECTED": "REJECTED",
        }[command.decision_code]
        revision = latest.revision + 1
        session.add(
            PreparationReviewRecord(
                id=command.command_id,
                tenant_id=context.tenant_id,
                review_id=latest.review_id,
                package_id=package.id,
                target_document_id=latest.target_document_id,
                target_version=latest.target_version,
                target_draft_id=latest.target_draft_id,
                target_draft_version=latest.target_draft_version,
                target_content_sha256=latest.target_content_sha256,
                revision=revision,
                state=state,
                decision_code=command.decision_code,
                decision_note=command.decision_note,
                actor_id=context.actor_id,
                membership_id=context.membership_id,
                command_id=command.command_id,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id,
            )
        )
        package.aggregate_revision += 1
        package.state = (
            "READY"
            if state == "ACCEPTED"
            else "A_REVIEW"
            if state == "RETURNED_WITH_CORRECTIONS"
            else "BLOCKED"
        )
        return self._outcome(
            aggregate_type="PreparationReview",
            aggregate_id=latest.review_id,
            revision=revision,
            event_type="PreparationReviewDecided",
            payload={
                "review_id": str(latest.review_id),
                "revision": revision,
                "decision_code": command.decision_code,
                "state": state,
            },
            result_code="PREPARATION_REVIEW_DECIDED",
        )

    def _correction(
        self, *, session: Session, command: AddPreparationCorrectionCommand, context: CommandContext
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.PATRON_ADMIN.value:
            raise CommandExecutionError("PATRON_REQUIRED")
        package = self._package(session=session, context=context, package_id=command.package_id)
        latest = self._latest_review(session=session, context=context, review_id=command.review_id)
        if (
            latest is None
            or latest.package_id != package.id
            or (
                command.target_document_id is not None
                and latest.target_document_id != command.target_document_id
            )
            or (
                latest.target_draft_id is not None
                and (
                    latest.target_draft_id != command.target_draft_id
                    or latest.target_draft_version != command.target_draft_version
                    or latest.target_content_sha256 != command.target_content_sha256
                )
            )
        ):
            raise CommandExecutionError("REVIEW_NOT_FOUND")
        if latest.state != "RETURNED_WITH_CORRECTIONS":
            raise CommandExecutionError("CORRECTIONS_NOT_REQUESTED")
        source_draft = None
        corrected_sha256 = None
        corrected_version = None
        if latest.target_draft_id is not None:
            if not command.corrected_content:
                raise CommandExecutionError("CORRECTED_RESPONSE_DRAFT_REQUIRED")
            source_draft = self._exact_response_draft(
                session=session,
                context=context,
                package=package,
                draft_id=latest.target_draft_id,
                version=latest.target_draft_version,
                expected_sha256=latest.target_content_sha256,
            )
            if source_draft.content_format in {"DOCX", "XLSX"}:
                raise CommandExecutionError(f"BUYER_{source_draft.content_format}_REFILL_REQUIRED")
            sections = list(source_draft.section_codes_json)
            refs = [UUID(item) for item in source_draft.source_refs_json]
            plan, source_facts = self.current_response_plan(
                session=session,
                package=package,
                command=cast(
                    _ResponsePlanFields,
                    SimpleNamespace(
                        section_codes=sections,
                        source_refs=refs,
                        plan_schema_version=command.plan_schema_version or 1,
                    ),
                ),
                context=context,
            )
            if (plan.plan_id, plan.version) != (
                source_draft.response_plan_id,
                source_draft.response_plan_version,
            ):
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            self.reread_response_plan_sources(
                session=session,
                plan=plan,
                source_facts=source_facts,
                tenant_id=package.tenant_id,
            )
            from app.modules.preparation.infrastructure.contribution_sources import (
                CONTRIBUTION_SOURCE_PREFIX,
                response_text_contains_private_data,
                validate_contribution_sources,
            )

            if response_text_contains_private_data(
                session,
                tenant_id=context.tenant_id,
                case_id=package.case_id,
                dce_version_id=package.dce_version_id,
                content=command.corrected_content,
                expected_plan=(str(plan.plan_id), plan.version, str(package.id)),
            ):
                raise CommandExecutionError("FINANCIAL_DATA_FORBIDDEN")

            original_content = self._storage.read(storage_key=source_draft.storage_key).decode(
                "utf-8"
            )
            original_sources = [
                line
                for line in original_content.splitlines()
                if line.startswith(CONTRIBUTION_SOURCE_PREFIX)
            ]
            corrected_sources = [
                line
                for line in command.corrected_content.splitlines()
                if line.startswith(CONTRIBUTION_SOURCE_PREFIX)
            ]
            if original_sources != corrected_sources:
                raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN")
            validate_contribution_sources(
                session,
                tenant_id=context.tenant_id,
                case_id=package.case_id,
                dce_version_id=package.dce_version_id,
                content=command.corrected_content,
                package_id=package.id,
            )
            corrected_version = source_draft.version + 1
            corrected_bytes = command.corrected_content.encode("utf-8")
            if len(corrected_bytes) > _MAX_RESPONSE_DRAFT_BYTES:
                raise CommandExecutionError("RESPONSE_DRAFT_TOO_LARGE")
            storage_key = (
                f"technical-response-drafts/{context.tenant_id}/{package.id}/"
                f"{source_draft.draft_id}/{corrected_version}.md"
            )
            try:
                corrected_sha256 = self._storage.write(
                    storage_key=storage_key, content=corrected_bytes
                )
            except Exception as error:
                raise CommandExecutionError("RESPONSE_DRAFT_STORAGE_FAILED") from error
            if corrected_sha256 != hashlib.sha256(corrected_bytes).hexdigest():
                raise CommandExecutionError("RESPONSE_DRAFT_STORAGE_FAILED")
        revision = (
            session.scalar(
                sa.select(
                    sa.func.coalesce(sa.func.max(PreparationReviewCorrectionRecord.revision), 0)
                ).where(
                    PreparationReviewCorrectionRecord.tenant_id == context.tenant_id,
                    PreparationReviewCorrectionRecord.review_id == latest.review_id,
                )
            )
            + 1
        )
        session.add(
            PreparationReviewCorrectionRecord(
                id=command.command_id,
                tenant_id=context.tenant_id,
                review_id=latest.review_id,
                review_revision=latest.revision,
                target_document_id=latest.target_document_id,
                target_draft_id=latest.target_draft_id,
                target_draft_version=latest.target_draft_version,
                target_content_sha256=latest.target_content_sha256,
                revision=revision,
                correction_code=command.correction_code,
                instruction=command.instruction,
                source_locator=command.source_locator,
                actor_id=context.actor_id,
                membership_id=context.membership_id,
                command_id=command.command_id,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id,
            )
        )
        if (
            source_draft is not None
            and corrected_sha256 is not None
            and corrected_version is not None
        ):
            session.add(
                TechnicalResponseDraftRecord(
                    id=command.command_id,
                    tenant_id=context.tenant_id,
                    draft_id=source_draft.draft_id,
                    package_id=package.id,
                    source_document_id=source_draft.source_document_id,
                    response_plan_id=source_draft.response_plan_id,
                    response_plan_version=source_draft.response_plan_version,
                    version=corrected_version,
                    state="DRAFT",
                    section_codes_json=list(source_draft.section_codes_json),
                    source_refs_json=list(source_draft.source_refs_json),
                    responsible_role="PATRON_REVIEWER",
                    content_sha256=corrected_sha256,
                    storage_key=storage_key,
                    actor_id=context.actor_id,
                    membership_id=context.membership_id,
                    command_id=command.command_id,
                    idempotency_key=command.idempotency_key,
                    correlation_id=command.correlation_id,
                )
            )
            session.flush()
            session.add(
                PreparationReviewRecord(
                    id=uuid4(),
                    tenant_id=context.tenant_id,
                    review_id=latest.review_id,
                    package_id=package.id,
                    target_document_id=latest.target_document_id,
                    target_version=latest.target_version,
                    target_draft_id=source_draft.draft_id,
                    target_draft_version=corrected_version,
                    target_content_sha256=corrected_sha256,
                    revision=latest.revision + 1,
                    state="REQUESTED",
                    decision_code=None,
                    decision_note=None,
                    actor_id=context.actor_id,
                    membership_id=context.membership_id,
                    command_id=uuid4(),
                    idempotency_key=uuid4(),
                    correlation_id=context.correlation_id,
                )
            )
        package.aggregate_revision += 1
        package.state = "A_REVIEW"
        if source_draft is not None and corrected_version is not None:
            return HandlerOutcome(
                result_code="PREPARATION_CORRECTION_ADDED",
                aggregate_refs=(
                    {
                        "aggregate_type": "PreparationReview",
                        "aggregate_id": str(latest.review_id),
                        "aggregate_revision": latest.revision + 1,
                    },
                    {
                        "aggregate_type": "TechnicalResponseDraft",
                        "aggregate_id": str(source_draft.draft_id),
                        "aggregate_revision": corrected_version,
                    },
                ),
                events=(
                    PendingDomainEvent(
                        aggregate_type="TechnicalResponseDraft",
                        aggregate_id=source_draft.draft_id,
                        aggregate_revision=corrected_version,
                        event_type="TechnicalResponseDraftCorrected",
                        payload={
                            "draft_id": str(source_draft.draft_id),
                            "version": corrected_version,
                            "response_plan_id": str(source_draft.response_plan_id),
                            "response_plan_version": source_draft.response_plan_version,
                        },
                    ),
                    PendingDomainEvent(
                        aggregate_type="PreparationReview",
                        aggregate_id=latest.review_id,
                        aggregate_revision=latest.revision + 1,
                        event_type="PreparationReviewRequested",
                        payload={
                            "review_id": str(latest.review_id),
                            "revision": latest.revision + 1,
                            "target_draft_version": corrected_version,
                            "state": "REQUESTED",
                        },
                    ),
                    PendingDomainEvent(
                        aggregate_type="PreparationReview",
                        aggregate_id=latest.review_id,
                        aggregate_revision=revision,
                        event_type="PreparationCorrectionAdded",
                        payload={
                            "review_id": str(latest.review_id),
                            "correction_revision": revision,
                            "correction_code": command.correction_code,
                            "draft_version": corrected_version,
                        },
                    ),
                ),
            )
        return self._outcome(
            aggregate_type="PreparationReview",
            aggregate_id=latest.review_id,
            revision=revision,
            event_type="PreparationCorrectionAdded",
            payload={
                "review_id": str(latest.review_id),
                "correction_revision": revision,
                "correction_code": command.correction_code,
                "draft_version": corrected_version,
            },
            result_code="PREPARATION_CORRECTION_ADDED",
        )

    def current_response_plan(
        self,
        *,
        session: Session,
        package: PreparationPackageRecord,
        command: _ResponsePlanFields | None,
        context: CommandContext,
        working: bool = False,
    ) -> tuple[PreparationResponsePlanRecord, dict[UUID, PreparationResponsePlanFact]]:
        plan = session.scalar(
            sa.select(PreparationResponsePlanRecord)
            .where(
                PreparationResponsePlanRecord.tenant_id == context.tenant_id,
                PreparationResponsePlanRecord.package_id == package.id,
            )
            .order_by(PreparationResponsePlanRecord.version.desc())
            .limit(1)
        )
        if plan is None:
            raise CommandExecutionError("RESPONSE_PLAN_REQUIRED")
        if plan.dce_version_id != package.dce_version_id:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        if self._source_reader is None:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        plan_items = plan.content_json.get("items")
        if not isinstance(plan_items, list):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        if working:
            if plan.state != "UNKNOWN" or not any(
                item.get("source_proposal_id") is None for item in plan_items
            ):
                raise CommandExecutionError("WORKING_DRAFT_REQUIRES_MISSING_SOURCES")
        elif plan.state != "SOURCES_CURRENT":
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        requirement_ids = {UUID(item["requirement_id"]) for item in plan_items}
        proposal_ids = {
            UUID(item["source_proposal_id"])
            for item in plan_items
            if item.get("source_proposal_id") is not None
        }
        sections = {item["section_code"] for item in plan_items}
        if command is not None and (
            set(command.section_codes) != sections
            or {str(ref) for ref in command.source_refs}
            != {str(proposal_id) for proposal_id in proposal_ids}
        ):
            raise CommandExecutionError("RESPONSE_PLAN_MISMATCH")
        distinguished = plan.content_json.get("schema_version") == 2
        if command is not None and getattr(
            command, "plan_schema_version", 1
        ) != plan.content_json.get("schema_version", 1):
            raise CommandExecutionError("RESPONSE_PLAN_MISMATCH")
        source_kinds = {
            UUID(i["requirement_id"]): i.get("source_kind", "ENTERPRISE_PROPOSAL")
            for i in plan_items
        }
        sources = self._source_reader.read(
            session=session,
            tenant_id=package.tenant_id,
            case_id=package.case_id,
            assignment_id=package.assignment_id,
            dce_version_id=package.dce_version_id,
            requirement_ids=requirement_ids,
            proposal_ids=proposal_ids,
            evaluated_at=context.received_at,
            **({"source_kinds": source_kinds} if distinguished else {}),
        )
        if not sources.dce_current:
            raise CommandExecutionError("VERSION_CONFLICT")
        if len(sources.requirement_states) != len(requirement_ids):
            raise CommandExecutionError("VERSION_CONFLICT")
        if len(sources.facts) != len(proposal_ids):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        if any(state != "CONFIRMED" for state in sources.requirement_states.values()):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        evidence_manifest = {
            source["source_proposal_id"]: source
            for source in plan.source_evidence_json
            if "source_proposal_id" in source
        }
        if distinguished:
            expected_buyers = {str(key): value for key, value in sources.buyer_sources.items()}
            stored_buyers = {
                item["requirement_id"]: item["buyer"]
                for item in plan.source_evidence_json
                if item.get("source_kind") == "DCE_REQUIREMENT"
            }
            if stored_buyers != expected_buyers or (
                not working
                and any(v.get("source_state") != "CURRENT_SOURCE" for v in expected_buyers.values())
            ):
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        for item in plan_items:
            if distinguished and item.get("source_kind") == "DCE_REQUIREMENT":
                continue
            if item.get("source_proposal_id") is None:
                if working:
                    continue
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            proposal_id = UUID(item["source_proposal_id"])
            fact = sources.facts.get(proposal_id)
            if fact is None:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            if fact.requirement_id != UUID(item["requirement_id"]) or fact.task_id is not None:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            if fact.validity_state == "EXPIRED" or fact.evidence_state == "EXPIRED":
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            if (
                fact.validity_state != "CURRENT"
                or fact.evidence_state != "CURRENT"
                or item.get("source_validity_state") != "CURRENT"
                or item.get("source_evidence_state") != "CURRENT"
            ):
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            if item.get("source_capability_version_id") != str(fact.capability_version_id):
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            stored = evidence_manifest.get(str(proposal_id))
            if stored is None:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            current_proofs = [
                {"document_id": str(document_id), "sha256": sha256}
                for document_id, sha256 in fact.proof_refs
            ]
            if stored["proofs"] != current_proofs:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        try:
            content_bytes = json.dumps(
                plan.content_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            evidence_bytes = json.dumps(
                plan.source_evidence_json,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        except (TypeError, ValueError) as error:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN") from error
        if (
            not _SHA256_RE.fullmatch(plan.plan_sha256)
            or hashlib.sha256(content_bytes).hexdigest() != plan.plan_sha256
            or not _SHA256_RE.fullmatch(plan.source_evidence_sha256)
            or hashlib.sha256(evidence_bytes).hexdigest() != plan.source_evidence_sha256
        ):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        return plan, sources.facts

    def _draft(
        self,
        *,
        session: Session,
        command: CreateTechnicalResponseDraftCommand,
        context: CommandContext,
    ) -> HandlerOutcome:
        if context.actor_kind != ActorKind.COLLABORATEUR.value:
            raise CommandExecutionError("COLLABORATOR_REQUIRED")
        package = self._package(session=session, context=context, package_id=command.package_id)
        if package.aggregate_revision != command.expected_package_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        if any(code not in _ALLOWED_SECTION_CODES for code in command.section_codes):
            raise CommandExecutionError("SECTION_CODE_INVALID")
        document = session.scalar(
            sa.select(GeneratedTechnicalDocumentRecord).where(
                GeneratedTechnicalDocumentRecord.tenant_id == context.tenant_id,
                GeneratedTechnicalDocumentRecord.id == command.source_document_id,
                GeneratedTechnicalDocumentRecord.package_id == package.id,
            )
        )
        if document is None:
            raise CommandExecutionError("SOURCE_DOCUMENT_NOT_FOUND")
        if document.document_kind != "TECHNICAL_RESPONSE" or document.state != "GENERATED":
            raise CommandExecutionError("SOURCE_DOCUMENT_NOT_FOUND")
        version = (
            session.scalar(
                sa.select(
                    sa.func.coalesce(sa.func.max(TechnicalResponseDraftRecord.version), 0)
                ).where(
                    TechnicalResponseDraftRecord.tenant_id == context.tenant_id,
                    TechnicalResponseDraftRecord.draft_id == command.draft_id,
                )
            )
            + 1
        )
        working = isinstance(command, CreateWorkingTechnicalResponseDraftCommand)
        refs = sorted({str(ref) for ref in command.source_refs})
        sections = sorted(set(command.section_codes))
        response_plan, source_facts = self.current_response_plan(
            session=session,
            package=package,
            command=command,
            context=context,
            working=working,
        )
        proof_counts = self.reread_response_plan_sources(
            session=session,
            plan=response_plan,
            source_facts=source_facts,
            tenant_id=package.tenant_id,
            working=working,
        )
        contribution_sources = None
        if command.contributions is not None:
            expected_pairs = {
                (UUID(item["requirement_id"]), item["section_code"])
                for item in response_plan.content_json["items"]
            }
            contributed_pairs = [
                (item.requirement_id, item.section_code) for item in command.contributions
            ]
            if set(contributed_pairs) != expected_pairs or len(contributed_pairs) != len(
                expected_pairs
            ):
                raise CommandExecutionError("RESPONSE_PLAN_MISMATCH")
            from app.modules.preparation.infrastructure.contribution_sources import (
                contribution_source_snapshots,
            )

            contribution_sources = contribution_source_snapshots(
                session,
                tenant_id=context.tenant_id,
                case_id=package.case_id,
                dce_version_id=package.dce_version_id,
                contributions=command.contributions,
                source_kinds={
                    UUID(i["requirement_id"]): i["source_kind"]
                    for i in response_plan.content_json["items"]
                }
                if response_plan.content_json.get("schema_version") == 2
                else None,
            )
        if working:
            content = self._build_working_content(
                response_plan, command.contributions, contribution_sources, version
            ).encode("utf-8")
        else:
            content = self._build_response_plan_content(
                session=session,
                plan=response_plan,
                source_facts=source_facts,
                proof_counts=proof_counts,
                tenant_id=package.tenant_id,
                draft_version=version,
                contributions=command.contributions,
                contribution_sources=contribution_sources,
            ).encode("utf-8")
        if len(content) > _MAX_RESPONSE_DRAFT_BYTES:
            raise CommandExecutionError("RESPONSE_DRAFT_TOO_LARGE")
        from app.modules.preparation.infrastructure.contribution_sources import (
            response_text_contains_private_data,
        )

        if response_text_contains_private_data(
            session,
            tenant_id=context.tenant_id,
            case_id=package.case_id,
            dce_version_id=package.dce_version_id,
            content=content.decode("utf-8"),
            expected_plan=(
                str(response_plan.plan_id),
                response_plan.version,
                str(response_plan.package_id),
            ),
        ):
            raise CommandExecutionError("FINANCIAL_DATA_FORBIDDEN")
        prefix = "technical-response-work-drafts" if working else "technical-response-drafts"
        storage_key = f"{prefix}/{context.tenant_id}/{package.id}/{command.draft_id}/{version}.md"
        content_sha256 = self._storage.write(storage_key=storage_key, content=content)
        session.add(
            TechnicalResponseDraftRecord(
                id=command.command_id,
                tenant_id=context.tenant_id,
                draft_id=command.draft_id,
                package_id=package.id,
                source_document_id=document.id,
                response_plan_id=response_plan.plan_id,
                response_plan_version=response_plan.version,
                version=version,
                state="DRAFT",
                section_codes_json=sections,
                source_refs_json=refs,
                responsible_role=command.responsible_role,
                content_sha256=content_sha256,
                storage_key=storage_key,
                actor_id=context.actor_id,
                membership_id=context.membership_id,
                command_id=command.command_id,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id,
            )
        )
        package.aggregate_revision += 1
        package.state = "IN_PREPARATION"
        return self._outcome(
            aggregate_type="TechnicalResponseDraft",
            aggregate_id=command.draft_id,
            revision=version,
            event_type="WorkingResponseDraftCreated"
            if working
            else "TechnicalResponseDraftCreated",
            payload={
                "draft_id": str(command.draft_id),
                "version": version,
                "package_id": str(package.id),
                "state": "DRAFT",
            },
            result_code="WORKING_RESPONSE_DRAFT_CREATED"
            if working
            else "TECHNICAL_RESPONSE_DRAFT_CREATED",
        )

    def reread_response_plan_sources(
        self,
        *,
        session: Session,
        plan: PreparationResponsePlanRecord,
        source_facts: dict[UUID, PreparationResponsePlanFact],
        tenant_id: UUID,
        working: bool = False,
    ) -> dict[UUID, int]:
        proof_hashes: dict[UUID, str] = {}
        proof_counts: dict[UUID, int] = {}
        try:
            for item in plan.content_json["items"]:
                if (
                    plan.content_json.get("schema_version") == 2
                    and item.get("source_kind") == "DCE_REQUIREMENT"
                ):
                    continue
                if working and item.get("source_proposal_id") is None:
                    continue
                proposal_id = UUID(item["source_proposal_id"])
                fact = source_facts.get(proposal_id)
                stored = next(
                    source
                    for source in plan.source_evidence_json
                    if source.get("source_proposal_id") == str(proposal_id)
                )
                if fact is None or not stored["proofs"]:
                    raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
                proof_counts[proposal_id] = len(stored["proofs"])
                current_refs = {
                    str(document_id): source_sha256
                    for document_id, source_sha256 in fact.proof_refs
                }
                stored_refs = {proof["document_id"]: proof["sha256"] for proof in stored["proofs"]}
                if current_refs != stored_refs:
                    raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
                for proof in stored["proofs"]:
                    document_id = UUID(proof["document_id"])
                    source_sha256 = proof["sha256"]
                    if not _SHA256_RE.fullmatch(source_sha256):
                        raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
                    if document_id in proof_hashes and proof_hashes[document_id] != source_sha256:
                        raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
                    proof_hashes[document_id] = source_sha256
        except CommandExecutionError:
            raise
        except (KeyError, TypeError, ValueError, StopIteration) as error:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN") from error

        if not proof_hashes:
            if working or plan.content_json.get("schema_version") == 2:
                return proof_counts
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        if self._source_storage is None:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        rows = session.execute(
            sa.select(EnterpriseDocumentRecord, EnterpriseDocumentUploadRecord)
            .join(
                EnterpriseDocumentUploadRecord,
                sa.and_(
                    EnterpriseDocumentUploadRecord.tenant_id == tenant_id,
                    EnterpriseDocumentUploadRecord.id == EnterpriseDocumentRecord.storage_object_id,
                    EnterpriseDocumentUploadRecord.document_id == EnterpriseDocumentRecord.id,
                    EnterpriseDocumentUploadRecord.company_id
                    == EnterpriseDocumentRecord.company_id,
                    EnterpriseDocumentUploadRecord.document_kind
                    == EnterpriseDocumentRecord.document_kind,
                    EnterpriseDocumentUploadRecord.sha256 == EnterpriseDocumentRecord.sha256,
                    EnterpriseDocumentUploadRecord.state == "CLEAN",
                    EnterpriseDocumentUploadRecord.scan_verdict == "CLEAN",
                ),
            )
            .where(
                EnterpriseDocumentRecord.tenant_id == tenant_id,
                EnterpriseDocumentRecord.id.in_(proof_hashes),
                document_verification_status_expression() == "VALIDATED",
            )
            .with_for_update(read=True, nowait=True, of=EnterpriseDocumentRecord)
        ).all()
        if len(rows) != len(proof_hashes):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        total_bytes = 0
        for document, upload in rows:
            source_sha256 = proof_hashes[document.id]
            byte_size = upload.actual_byte_size
            if (
                byte_size is None
                or byte_size <= 0
                or byte_size > _MAX_RESPONSE_PLAN_SOURCE_BYTES - total_bytes
                or upload.sha256 != source_sha256
                or document.sha256 != source_sha256
            ):
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            try:
                reread_size, reread_sha256 = self._source_storage.read_digest(
                    storage_key=upload.storage_key,
                    max_bytes=_MAX_RESPONSE_PLAN_SOURCE_BYTES - total_bytes,
                )
            except Exception as error:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN") from error
            if reread_size != byte_size or reread_sha256 != source_sha256:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            total_bytes += reread_size
        return proof_counts

    @staticmethod
    def _build_working_content(plan, contributions, sources, version):
        from app.modules.preparation.infrastructure.contribution_sources import (
            CONTRIBUTION_SOURCE_PREFIX,
        )

        data = {
            "schema_version": 1,
            "package_id": str(plan.package_id),
            "dce_version_id": str(plan.dce_version_id),
            "plan_id": str(plan.plan_id),
            "plan_version": plan.version,
            "contributions": [item.model_dump(mode="json") for item in contributions],
        }
        lines = [
            "- Working response data : " + json.dumps(data, ensure_ascii=False, sort_keys=True),
            "# Brouillon de travail — non admissible à une revue formelle",
            "",
            f"Plan exact : {plan.plan_id} · version {plan.version}",
            f"Brouillon : version {version}",
            "Sources entreprise incomplètes : UNKNOWN. Aucune conformité ou validation déduite.",
            "",
        ]
        evidence = {
            item["source_proposal_id"]: item
            for item in plan.source_evidence_json
            if "source_proposal_id" in item
        }
        items = {item["requirement_id"]: item for item in plan.content_json["items"]}
        for contribution in sorted(
            contributions, key=lambda item: (item.section_code, str(item.requirement_id))
        ):
            item = items[str(contribution.requirement_id)]
            source = {
                "buyer": sources[contribution.requirement_id],
                "enterprise": evidence.get(item.get("source_proposal_id"), {"state": "UNKNOWN"}),
                "coverage": "UNKNOWN",
                "working_only": True,
                "human_content_present": bool(contribution.content),
                "source_proposal_id": item.get("source_proposal_id"),
                "capability_version_id": item.get("source_capability_version_id"),
                "section_code": contribution.section_code,
                "response_plan_id": str(plan.plan_id),
                "response_plan_version": plan.version,
            }
            lines.extend(
                [
                    f"## {contribution.section_code} · {contribution.requirement_id}",
                    contribution.content or "Contenu non rédigé : UNKNOWN.",
                    "Manques : "
                    + (contribution.missing or "Absence de manque non démontrée : UNKNOWN."),
                    CONTRIBUTION_SOURCE_PREFIX
                    + json.dumps(source, ensure_ascii=False, sort_keys=True, default=str),
                    "",
                ]
            )
        return "\n".join(lines)

    @staticmethod
    def _build_response_plan_content(
        *,
        session: Session,
        plan: PreparationResponsePlanRecord,
        source_facts: dict[UUID, PreparationResponsePlanFact],
        proof_counts: dict[UUID, int],
        tenant_id: UUID,
        draft_version: int,
        contributions=None,
        contribution_sources=None,
    ) -> str:
        capability_version_ids = {fact.capability_version_id for fact in source_facts.values()}
        rows = session.execute(
            sa.select(
                EnterpriseCapabilityVersionRecord.id,
                EnterpriseCapabilityRecord.name,
                EnterpriseCapabilityVersionRecord.title,
                EnterpriseCapabilityVersionRecord.version_number,
            )
            .join(
                EnterpriseCapabilityRecord,
                sa.and_(
                    EnterpriseCapabilityRecord.tenant_id == tenant_id,
                    EnterpriseCapabilityRecord.id
                    == EnterpriseCapabilityVersionRecord.capability_id,
                ),
            )
            .where(
                EnterpriseCapabilityVersionRecord.tenant_id == tenant_id,
                EnterpriseCapabilityVersionRecord.id.in_(capability_version_ids),
            )
        ).all()
        capabilities = {row.id: row for row in rows}
        if len(capabilities) != len(capability_version_ids):
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
        items: list[ResponsePlanDraftItem] = []
        for item in plan.content_json["items"]:
            if (
                plan.content_json.get("schema_version") == 2
                and item.get("source_kind") == "DCE_REQUIREMENT"
            ):
                buyer = (
                    contribution_sources.get(UUID(item["requirement_id"]), {})
                    if contribution_sources
                    else {}
                )
                items.append(
                    ResponsePlanDraftItem(
                        requirement_id=UUID(item["requirement_id"]),
                        section_code=item["section_code"],
                        capability_name=None,
                        capability_title=None,
                        capability_version_number=None,
                        verified_source_count=0,
                        source_kind="DCE_REQUIREMENT",
                        buyer_source_state=item["buyer_source_state"],
                        source_snapshot=json.dumps(
                            {
                                "buyer": buyer,
                                "enterprise": {"state": "UNKNOWN"},
                                "source_kind": "DCE_REQUIREMENT",
                                "response_plan_id": str(plan.plan_id),
                                "response_plan_version": plan.version,
                                "section_code": item["section_code"],
                                "human_content_present": any(
                                    c.requirement_id == UUID(item["requirement_id"]) and c.content
                                    for c in contributions or []
                                ),
                                "applicability": item.get("applicability_state", "UNKNOWN"),
                                "coverage": "UNKNOWN",
                            },
                            ensure_ascii=False,
                            sort_keys=True,
                            default=str,
                        ),
                    )
                )
                continue
            proposal_id = UUID(item["source_proposal_id"])
            fact = source_facts.get(proposal_id)
            capability = capabilities.get(fact.capability_version_id) if fact is not None else None
            if fact is None or capability is None or proposal_id not in proof_counts:
                raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN")
            items.append(
                ResponsePlanDraftItem(
                    requirement_id=UUID(item["requirement_id"]),
                    section_code=item["section_code"],
                    capability_name=capability.name,
                    capability_title=capability.title,
                    capability_version_number=capability.version_number,
                    verified_source_count=proof_counts[proposal_id],
                    source_snapshot=json.dumps(
                        {
                            "buyer": contribution_sources.get(UUID(item["requirement_id"]), {})
                            if contribution_sources
                            else {},
                            "enterprise": next(
                                source
                                for source in plan.source_evidence_json
                                if source.get("source_proposal_id") == str(proposal_id)
                            ),
                            "source_proposal_id": str(proposal_id),
                            "capability_version_id": str(fact.capability_version_id),
                            "response_plan_id": str(plan.plan_id),
                            "response_plan_version": plan.version,
                            "human_content_present": any(
                                c.requirement_id == UUID(item["requirement_id"])
                                and c.section_code == item["section_code"]
                                and c.content
                                for c in contributions
                            ),
                            "section_code": item["section_code"],
                            "applicability": "UNKNOWN",
                            "coverage": "UNKNOWN",
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                        default=str,
                    )
                    if contributions is not None
                    else None,
                )
            )
        try:
            return build_response_plan_draft(
                plan_version=plan.version,
                draft_version=draft_version,
                items=tuple(items),
                contributions=tuple(contributions) if contributions is not None else None,
            )
        except ValueError as error:
            raise CommandExecutionError("RESPONSE_PLAN_UNKNOWN") from error

    @staticmethod
    def _outcome(
        *,
        aggregate_type: str,
        aggregate_id: UUID,
        revision: int,
        event_type: str,
        payload: dict[str, object],
        result_code: str,
    ) -> HandlerOutcome:
        return HandlerOutcome(
            result_code=result_code,
            aggregate_refs=(
                {
                    "aggregate_type": aggregate_type,
                    "aggregate_id": str(aggregate_id),
                    "aggregate_revision": revision,
                },
            ),
            events=(
                PendingDomainEvent(
                    aggregate_type=aggregate_type,
                    aggregate_id=aggregate_id,
                    aggregate_revision=revision,
                    event_type=event_type,
                    payload=payload,
                ),
            ),
        )


def preparation_review_handlers(
    *,
    storage: GeneratedDocumentStorage,
    source_reader: PreparationResponsePlanSourceReader | None = None,
    source_storage: PreparationPrivateSourceDigestReader | None = None,
) -> dict[str, PreparationReviewHandler]:
    handler = PreparationReviewHandler(
        storage=storage,
        source_reader=source_reader,
        source_storage=source_storage,
    )
    return {command_type: handler for command_type in _REVIEW_COMMANDS}

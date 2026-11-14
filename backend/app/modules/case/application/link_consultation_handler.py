"""Transactional first Case/Consultation relationship, distinct from DCE admission."""

from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.modules.case.application.commands import LinkCaseConsultationCommand
from app.modules.case.infrastructure.models.case import CaseConsultationLinkRecord, CaseRecord
from app.modules.dce.infrastructure.models.consultation import ConsultationRecord
from app.platform.events.dispatcher import CommandContext, HandlerOutcome, PendingDomainEvent


class LinkCaseConsultationHandler:
    def execute(
        self, *, session: Session, command: LinkCaseConsultationCommand, context: CommandContext
    ) -> HandlerOutcome:
        # Keep the consultation -> Case lock order used by DCE applicability.
        consultation = session.scalar(
            sa.select(ConsultationRecord)
            .where(
                ConsultationRecord.tenant_id == context.tenant_id,
                ConsultationRecord.id == command.consultation_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (
            consultation is None
            or consultation.lifecycle != "OPEN"
            or consultation.aggregate_revision != command.consultation_revision
        ):
            raise ValueError("CONSULTATION_REQUIRED_OR_STALE")
        case = session.scalar(
            sa.select(CaseRecord)
            .where(
                CaseRecord.tenant_id == context.tenant_id,
                CaseRecord.id == command.case_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if case is None or case.lifecycle != "ACTIVE":
            raise ValueError("CASE_NOT_FOUND_OR_FORBIDDEN")
        if case.aggregate_revision != command.expected_case_revision:
            raise ValueError("VERSION_CONFLICT")
        prior = session.scalar(
            sa.select(CaseConsultationLinkRecord.id)
            .where(
                CaseConsultationLinkRecord.tenant_id == context.tenant_id,
                CaseConsultationLinkRecord.case_id == case.id,
            )
            .limit(1)
        )
        if case.consultation_id is not None or case.applicable_dce_version_id is not None or prior:
            raise ValueError("CONSULTATION_ALREADY_LINKED_OR_REVIEW_REQUIRED")
        case.consultation_id = consultation.id
        case.aggregate_revision += 1
        case.updated_by_actor_id = context.actor_id
        session.add(
            CaseConsultationLinkRecord(
                id=uuid4(),
                tenant_id=context.tenant_id,
                case_id=case.id,
                consultation_id=consultation.id,
                scope_snapshot_json=dict(case.scope_json),
                rationale=command.reason,
                is_current=True,
                created_by_actor_id=context.actor_id,
            )
        )
        event = PendingDomainEvent(
            aggregate_type="CASE",
            aggregate_id=case.id,
            aggregate_revision=case.aggregate_revision,
            event_type="CASE_CONSULTATION_LINKED",
            payload={
                "case_id": str(case.id),
                "tenant_id": str(context.tenant_id),
                "consultation_id": str(consultation.id),
                "consultation_revision": command.consultation_revision,
            },
        )
        return HandlerOutcome(
            result_code="CASE_CONSULTATION_LINKED",
            aggregate_refs=(
                {
                    "aggregate_type": "AFF",
                    "aggregate_id": str(case.id),
                    "aggregate_revision": case.aggregate_revision,
                },
            ),
            events=(event,),
        )

"""Transactional human release on the exact private and commercial bytes."""

import hashlib
import json

import sqlalchemy as sa

from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.membership.application.buyer_price_draft_commands import BuyerPriceItemInput
from app.modules.membership.application.buyer_price_preview import (
    build_buyer_price_preview,
    project_commercial_price,
)
from app.modules.membership.infrastructure.buyer_price_drafts import SaveBuyerPriceDraftHandler
from app.modules.pricing.infrastructure.models.buyer_price_draft import (
    BuyerPriceDraftRecord,
    BuyerPriceDraftVersionRecord,
)
from app.modules.pricing.infrastructure.models.buyer_price_release import buyer_price_release_acts
from app.modules.pricing.infrastructure.models.financial import FinancialReportSnapshotRecord
from app.platform.events.dispatcher import CommandExecutionError, HandlerOutcome, PendingDomainEvent


class ReleaseBuyerPriceHandler(SaveBuyerPriceDraftHandler):
    def execute(self, *, session, command, context):
        self.authorize_context(session=session, command=command, context=context)
        root = session.scalar(
            sa.select(BuyerPriceDraftRecord)
            .where(
                BuyerPriceDraftRecord.tenant_id == context.tenant_id,
                BuyerPriceDraftRecord.case_id == command.case_id,
                BuyerPriceDraftRecord.id == command.document_id,
            )
            .with_for_update()
        )
        if root is None or root.aggregate_revision != command.version:
            raise CommandExecutionError("VERSION_CONFLICT")
        row = session.scalar(
            sa.select(BuyerPriceDraftVersionRecord).where(
                BuyerPriceDraftVersionRecord.tenant_id == context.tenant_id,
                BuyerPriceDraftVersionRecord.document_id == command.document_id,
                BuyerPriceDraftVersionRecord.case_id == command.case_id,
                BuyerPriceDraftVersionRecord.version == command.version,
            )
        )
        if row is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        current_case_revision = session.scalar(
            sa.select(CaseRecord.aggregate_revision).where(
                CaseRecord.tenant_id == context.tenant_id,
                CaseRecord.id == command.case_id,
            )
        )
        if current_case_revision != command.expected_case_revision:
            raise CommandExecutionError("PRICE_CASE_CONTEXT_CHANGED")
        private_sha = hashlib.sha256(row.content_text.encode("utf-8")).hexdigest()
        if private_sha != row.content_sha256 or private_sha != command.expected_private_sha256:
            raise CommandExecutionError("PRIVATE_PRICE_CONTENT_UNKNOWN")
        latest = session.scalar(
            sa.select(FinancialReportSnapshotRecord)
            .where(
                FinancialReportSnapshotRecord.tenant_id == context.tenant_id,
                FinancialReportSnapshotRecord.case_id == command.case_id,
                FinancialReportSnapshotRecord.state == "PUBLISHED",
            )
            .order_by(
                FinancialReportSnapshotRecord.published_at.desc(),
                FinancialReportSnapshotRecord.id.desc(),
            )
            .limit(1)
            .with_for_update(read=True)
        )
        if (
            latest is None
            or latest.id != row.report_id
            or latest.aggregate_revision != row.report_revision
        ):
            raise CommandExecutionError("PRICE_SOURCE_CHANGED")
        body = json.loads(row.content_text)
        selections = [
            BuyerPriceItemInput(
                source_line_id=item["source_line_id"],
                lot_reference=item["lot_reference"],
                buyer_label=item["buyer_label"],
                amount_is_ht=item["amount_basis"] == "HT",
                unit_price_ht_minor=item["unit_price_ht_minor"],
            ).selection()
            for item in body["lines"]
        ]
        report = self._financial.get_in_session(
            session,
            tenant_id=context.tenant_id,
            case_id=command.case_id,
            report_id=row.report_id,
            state="PUBLISHED",
        )
        if report is None:
            raise CommandExecutionError("PRICE_SOURCE_CHANGED")
        try:
            preview = build_buyer_price_preview(report, row.report_revision, selections)
            if preview["content_sha256"] != private_sha:
                raise ValueError("PRICE_SOURCE_CHANGED")
            commercial = project_commercial_price(preview)
        except ValueError as error:
            raise CommandExecutionError(str(error)) from error
        commercial_sha = hashlib.sha256(commercial).hexdigest()
        if commercial_sha != command.expected_commercial_sha256:
            raise CommandExecutionError("COMMERCIAL_PRICE_CONTENT_CHANGED")
        case = session.scalar(
            sa.select(CaseRecord).where(
                CaseRecord.tenant_id == context.tenant_id,
                CaseRecord.id == command.case_id,
            )
        )
        session.execute(
            buyer_price_release_acts.insert().values(
                id=command.command_id,
                tenant_id=context.tenant_id,
                case_id=command.case_id,
                document_id=command.document_id,
                version=command.version,
                private_sha256=private_sha,
                commercial_sha256=commercial_sha,
                commercial_content=commercial.decode("utf-8"),
                justification=command.justification,
                patron_membership_id=context.membership_id,
                created_at=context.received_at,
                dce_version_id=case.applicable_dce_version_id,
                case_scope_fingerprint=case.scope_fingerprint,
                case_revision=case.aggregate_revision,
            )
        )
        return HandlerOutcome(
            result_code="BUYER_PRICE_RELEASE_RECORDED",
            aggregate_refs=(
                {
                    "aggregate_type": "BuyerPriceRelease",
                    "aggregate_id": str(command.command_id),
                    "aggregate_revision": 1,
                },
            ),
            events=(
                PendingDomainEvent(
                    aggregate_type="BuyerPriceRelease",
                    aggregate_id=command.command_id,
                    aggregate_revision=1,
                    event_type="BuyerPriceReleaseRecorded",
                    payload={
                        "release_id": str(command.command_id),
                        "document_id": str(command.document_id),
                        "version": command.version,
                    },
                ),
            ),
        )

"""Transactional private working versions using the existing financial reader."""

import hashlib
import json
from uuid import uuid4

import sqlalchemy as sa

from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.membership.application.buyer_price_draft_commands import BuyerPriceItemInput
from app.modules.membership.application.buyer_price_drafts import (
    BuyerPriceDraftReference,
    BuyerPriceDraftView,
)
from app.modules.membership.application.buyer_price_preview import build_buyer_price_preview
from app.modules.membership.infrastructure.financial_report_reader import (
    SqlAlchemyFinancialReportReader,
)
from app.modules.pricing.infrastructure.models.buyer_price_draft import (
    BuyerPriceDraftRecord,
    BuyerPriceDraftVersionRecord,
)
from app.modules.pricing.infrastructure.models.financial import FinancialReportSnapshotRecord
from app.platform.events.dispatcher import CommandExecutionError, HandlerOutcome, PendingDomainEvent
from app.platform.persistence.models import TenantRecord
from app.platform.security.models import IdentityRecord, TenantMembershipRecord


def _reference(row):
    return BuyerPriceDraftReference(
        row.document_id,
        row.version,
        row.report_id,
        row.report_revision,
        row.content_sha256,
        row.created_at,
    )


def _require_owner(session, *, tenant_id, membership_id, identity_id, actor_kind):
    if actor_kind != "PATRON_ADMIN" or membership_id is None or identity_id is None:
        raise PermissionError("FORBIDDEN")
    tenant = session.scalar(
        sa.select(TenantRecord).where(TenantRecord.id == tenant_id).with_for_update(read=True)
    )
    identity = session.scalar(
        sa.select(IdentityRecord).where(IdentityRecord.id == identity_id).with_for_update(read=True)
    )
    member = session.scalar(
        sa.select(TenantMembershipRecord)
        .where(
            TenantMembershipRecord.tenant_id == tenant_id,
            TenantMembershipRecord.id == membership_id,
            TenantMembershipRecord.identity_id == identity_id,
        )
        .with_for_update(read=True)
    )
    if (
        tenant is None
        or tenant.lifecycle != "ACTIVE"
        or identity is None
        or identity.lifecycle != "ACTIVE"
        or member is None
        or member.role != "PATRON_ADMIN"
        or member.state != "ACTIVE"
    ):
        raise PermissionError("FORBIDDEN")


class SqlAlchemyBuyerPriceDraftReader:
    def __init__(self, session_factory):
        self._sessions = session_factory
        self._financial = SqlAlchemyFinancialReportReader(session_factory)

    def list_references(self, *, actor, case_id):
        tenant_id = actor.tenant_id
        with self._sessions() as session:
            _require_owner(
                session,
                tenant_id=tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            if (
                session.scalar(
                    sa.select(CaseRecord.id).where(
                        CaseRecord.tenant_id == tenant_id, CaseRecord.id == case_id
                    )
                )
                is None
            ):
                return None
            rows = session.scalars(
                sa.select(BuyerPriceDraftVersionRecord)
                .where(
                    BuyerPriceDraftVersionRecord.tenant_id == tenant_id,
                    BuyerPriceDraftVersionRecord.case_id == case_id,
                )
                .order_by(
                    BuyerPriceDraftVersionRecord.created_at.desc(),
                    BuyerPriceDraftVersionRecord.document_id,
                    BuyerPriceDraftVersionRecord.version.desc(),
                )
                .limit(50)
            ).all()
            return tuple(_reference(row) for row in rows)

    def get_version(self, *, actor, case_id, document_id, version, current_only=False):
        tenant_id = actor.tenant_id
        with self._sessions() as session:
            if current_only:
                session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            _require_owner(
                session,
                tenant_id=tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            row = session.scalar(
                sa.select(BuyerPriceDraftVersionRecord).where(
                    BuyerPriceDraftVersionRecord.tenant_id == tenant_id,
                    BuyerPriceDraftVersionRecord.case_id == case_id,
                    BuyerPriceDraftVersionRecord.document_id == document_id,
                    BuyerPriceDraftVersionRecord.version == version,
                )
            )
            if row is None:
                return None
            if hashlib.sha256(row.content_text.encode("utf-8")).hexdigest() != row.content_sha256:
                return BuyerPriceDraftView(_reference(row), "UNKNOWN", None)
            try:
                content = json.loads(row.content_text)
                if (
                    content["case_id"] != str(case_id)
                    or content["report_id"] != str(row.report_id)
                    or content["report_revision"] != row.report_revision
                ):
                    raise ValueError("CONTEXT_CHANGED")
                selections = [
                    BuyerPriceItemInput(
                        source_line_id=item["source_line_id"],
                        lot_reference=item["lot_reference"],
                        buyer_label=item["buyer_label"],
                        amount_is_ht=item["amount_basis"] == "HT",
                        unit_price_ht_minor=item["unit_price_ht_minor"],
                    ).selection()
                    for item in content["lines"]
                ]
            except (KeyError, TypeError, ValueError):
                return BuyerPriceDraftView(_reference(row), "UNKNOWN", None)
            preview = {**content, "content_sha256": row.content_sha256}
            if current_only:
                latest_version = session.scalar(
                    sa.select(BuyerPriceDraftRecord.aggregate_revision).where(
                        BuyerPriceDraftRecord.tenant_id == tenant_id,
                        BuyerPriceDraftRecord.case_id == case_id,
                        BuyerPriceDraftRecord.id == document_id,
                    )
                )
                latest_report = session.scalar(
                    sa.select(FinancialReportSnapshotRecord.id)
                    .where(
                        FinancialReportSnapshotRecord.tenant_id == tenant_id,
                        FinancialReportSnapshotRecord.case_id == case_id,
                        FinancialReportSnapshotRecord.state == "PUBLISHED",
                    )
                    .order_by(
                        FinancialReportSnapshotRecord.published_at.desc(),
                        FinancialReportSnapshotRecord.id.desc(),
                    )
                    .limit(1)
                )
                if latest_version != version or latest_report != row.report_id:
                    return BuyerPriceDraftView(_reference(row), "UNKNOWN", preview)
            report = self._financial.get_in_session(
                session,
                tenant_id=tenant_id,
                case_id=case_id,
                report_id=row.report_id,
                state="PUBLISHED",
            )
            source_state = "UNKNOWN"
            if report is not None:
                try:
                    current = build_buyer_price_preview(report, row.report_revision, selections)
                    if current["content_sha256"] == row.content_sha256:
                        source_state = "EXACT_PUBLISHED"
                except ValueError:
                    pass
            case_revision = (
                session.scalar(
                    sa.select(CaseRecord.aggregate_revision).where(
                        CaseRecord.tenant_id == tenant_id,
                        CaseRecord.id == case_id,
                    )
                )
                if current_only
                else None
            )
            return BuyerPriceDraftView(_reference(row), source_state, preview, case_revision)

    def get_file(self, *, actor, case_id, document_id, version):
        with self._sessions() as session:
            _require_owner(
                session,
                tenant_id=actor.tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            row = session.scalar(
                sa.select(BuyerPriceDraftVersionRecord).where(
                    BuyerPriceDraftVersionRecord.tenant_id == actor.tenant_id,
                    BuyerPriceDraftVersionRecord.case_id == case_id,
                    BuyerPriceDraftVersionRecord.document_id == document_id,
                    BuyerPriceDraftVersionRecord.version == version,
                )
            )
            if row is None:
                return None
            content = row.content_text.encode("utf-8")
            if hashlib.sha256(content).hexdigest() != row.content_sha256:
                raise CommandExecutionError("PRIVATE_PRICE_CONTENT_UNKNOWN")
            return content, row.content_sha256

    def list_release_acts(self, *, actor, case_id, document_id, version):
        from app.modules.pricing.infrastructure.models.buyer_price_release import (
            buyer_price_release_acts,
        )

        with self._sessions() as session:
            _require_owner(
                session,
                tenant_id=actor.tenant_id,
                membership_id=actor.membership_id,
                identity_id=actor.identity_id,
                actor_kind=actor.actor_kind.value,
            )
            exists = session.scalar(
                sa.select(BuyerPriceDraftVersionRecord.id).where(
                    BuyerPriceDraftVersionRecord.tenant_id == actor.tenant_id,
                    BuyerPriceDraftVersionRecord.case_id == case_id,
                    BuyerPriceDraftVersionRecord.document_id == document_id,
                    BuyerPriceDraftVersionRecord.version == version,
                )
            )
            if exists is None:
                return None
            rows = (
                session.execute(
                    sa.select(
                        buyer_price_release_acts.c.id.label("release_id"),
                        buyer_price_release_acts.c.private_sha256,
                        buyer_price_release_acts.c.commercial_sha256,
                        buyer_price_release_acts.c.justification,
                        buyer_price_release_acts.c.created_at,
                        buyer_price_release_acts.c.dce_version_id,
                        buyer_price_release_acts.c.case_scope_fingerprint,
                    )
                    .where(
                        buyer_price_release_acts.c.tenant_id == actor.tenant_id,
                        buyer_price_release_acts.c.case_id == case_id,
                        buyer_price_release_acts.c.document_id == document_id,
                        buyer_price_release_acts.c.version == version,
                    )
                    .order_by(
                        buyer_price_release_acts.c.created_at.desc(),
                        buyer_price_release_acts.c.id.desc(),
                    )
                    .limit(50)
                )
                .mappings()
                .all()
            )
            return tuple(dict(row) for row in rows)


class SaveBuyerPriceDraftHandler:
    def __init__(self, financial_reader):
        self._financial = financial_reader

    def authorize_context(self, *, session, command, context):
        try:
            _require_owner(
                session,
                tenant_id=context.tenant_id,
                membership_id=context.membership_id,
                identity_id=context.identity_id,
                actor_kind=context.actor_kind,
            )
        except PermissionError as error:
            raise CommandExecutionError("FORBIDDEN") from error
        case = session.scalar(
            sa.select(CaseRecord)
            .where(CaseRecord.tenant_id == context.tenant_id, CaseRecord.id == command.case_id)
            .with_for_update()
        )
        if case is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")

    def execute(self, *, session, command, context):
        # Recheck even when invoked directly rather than through the dispatcher.
        self.authorize_context(session=session, command=command, context=context)
        session.scalar(
            sa.select(FinancialReportSnapshotRecord)
            .where(
                FinancialReportSnapshotRecord.tenant_id == context.tenant_id,
                FinancialReportSnapshotRecord.case_id == command.case_id,
                FinancialReportSnapshotRecord.id == command.report_id,
            )
            .with_for_update()
        )
        report = self._financial.get_in_session(
            session,
            tenant_id=context.tenant_id,
            case_id=command.case_id,
            report_id=command.report_id,
            state="PUBLISHED",
        )
        if report is None:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        try:
            preview = build_buyer_price_preview(
                report, command.expected_revision, [item.selection() for item in command.items]
            )
        except ValueError as error:
            raise CommandExecutionError(str(error)) from error
        if preview["content_sha256"] != command.expected_preview_sha256:
            raise CommandExecutionError("PREVIEW_CHANGED")
        root = session.scalar(
            sa.select(BuyerPriceDraftRecord)
            .where(
                BuyerPriceDraftRecord.tenant_id == context.tenant_id,
                BuyerPriceDraftRecord.id == command.document_id,
            )
            .with_for_update()
        )
        if root is not None and root.case_id != command.case_id:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        if (
            root.aggregate_revision if root is not None else 0
        ) != command.expected_document_version:
            raise CommandExecutionError("VERSION_CONFLICT")
        version = command.expected_document_version + 1
        if root is None:
            root = BuyerPriceDraftRecord(
                id=command.document_id,
                tenant_id=context.tenant_id,
                case_id=command.case_id,
                aggregate_revision=version,
            )
            session.add(root)
            session.flush()
        else:
            root.aggregate_revision = version
        body = {key: value for key, value in preview.items() if key != "content_sha256"}
        content = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if len(content.encode("utf-8")) > 131072:
            raise CommandExecutionError("PRICE_DRAFT_TOO_LARGE")
        session.add(
            BuyerPriceDraftVersionRecord(
                id=uuid4(),
                tenant_id=context.tenant_id,
                document_id=root.id,
                case_id=root.case_id,
                version=version,
                report_id=report.report_id,
                report_revision=report.aggregate_revision,
                content_text=content,
                content_sha256=command.expected_preview_sha256,
                patron_membership_id=context.membership_id,
            )
        )
        return HandlerOutcome(
            result_code="BUYER_PRICE_DRAFT_SAVED",
            aggregate_refs=(
                {
                    "aggregate_type": "BuyerPriceDraft",
                    "aggregate_id": str(root.id),
                    "aggregate_revision": version,
                },
            ),
            events=(
                PendingDomainEvent(
                    aggregate_type="BuyerPriceDraft",
                    aggregate_id=root.id,
                    aggregate_revision=version,
                    event_type="BuyerPriceDraftSaved",
                    payload={
                        "document_id": str(root.id),
                        "version": version,
                        "case_id": str(root.case_id),
                    },
                ),
            ),
        )

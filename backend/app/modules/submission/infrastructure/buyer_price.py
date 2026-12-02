"""Resolve only the commercial bytes of one exact, still-current human act."""

import hashlib
import json
from uuid import UUID

import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.membership.application.buyer_price_preview import project_commercial_price
from app.modules.pricing.infrastructure.models.buyer_price_draft import (
    BuyerPriceDraftRecord,
    BuyerPriceDraftVersionRecord,
)
from app.modules.pricing.infrastructure.models.buyer_price_release import buyer_price_release_acts
from app.modules.pricing.infrastructure.models.financial import FinancialReportSnapshotRecord
from app.platform.events.dispatcher import CommandExecutionError


def read_released_price(*, session, tenant_id, case_id, release_id):
    case = session.scalar(
        sa.select(CaseRecord)
        .where(
            CaseRecord.tenant_id == tenant_id,
            CaseRecord.id == case_id,
        )
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
    )
    act = (
        session.execute(
            sa.select(buyer_price_release_acts).where(
                buyer_price_release_acts.c.tenant_id == tenant_id,
                buyer_price_release_acts.c.case_id == case_id,
                buyer_price_release_acts.c.id == release_id,
            )
        )
        .mappings()
        .one_or_none()
    )
    if case is None:
        raise CommandExecutionError("BUYER_PRICE_RELEASE_UNKNOWN")
    if act is None:
        from app.modules.membership.infrastructure.native_buyer_price import (
            read_native_released_price,
        )

        return read_native_released_price(
            session=session, tenant_id=tenant_id, case_id=case_id, release_id=release_id
        )
    root = session.scalar(
        sa.select(BuyerPriceDraftRecord)
        .where(
            BuyerPriceDraftRecord.tenant_id == tenant_id,
            BuyerPriceDraftRecord.case_id == case_id,
            BuyerPriceDraftRecord.id == act["document_id"],
        )
        .with_for_update(read=True)
    )
    version = session.scalar(
        sa.select(BuyerPriceDraftVersionRecord).where(
            BuyerPriceDraftVersionRecord.tenant_id == tenant_id,
            BuyerPriceDraftVersionRecord.case_id == case_id,
            BuyerPriceDraftVersionRecord.document_id == act["document_id"],
            BuyerPriceDraftVersionRecord.version == act["version"],
        )
    )
    published = session.scalar(
        sa.select(FinancialReportSnapshotRecord)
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
    if (
        root is None
        or version is None
        or published is None
        or root.aggregate_revision != act["version"]
        or version.report_id != published.id
        or version.report_revision != published.aggregate_revision
        or case.aggregate_revision != act["case_revision"]
        or case.applicable_dce_version_id != act["dce_version_id"]
        or case.scope_fingerprint != act["case_scope_fingerprint"]
    ):
        raise CommandExecutionError("BUYER_PRICE_RELEASE_STALE")
    content = act["commercial_content"].encode("utf-8")
    private = version.content_text.encode("utf-8")
    try:
        projected = project_commercial_price(json.loads(private))
    except (ValueError, KeyError, TypeError) as error:
        raise CommandExecutionError("BUYER_PRICE_RELEASE_UNKNOWN") from error
    if (
        not 1 <= len(content) <= 131072
        or hashlib.sha256(content).hexdigest() != act["commercial_sha256"]
        or hashlib.sha256(private).hexdigest() != act["private_sha256"]
        or version.content_sha256 != act["private_sha256"]
        or projected != content
    ):
        raise CommandExecutionError("BUYER_PRICE_RELEASE_UNKNOWN")
    return {
        "kind": "RELEASED_BUYER_PRICE",
        "release_id": str(act["id"]),
        "report_id": str(version.report_id),
        "report_revision": version.report_revision,
        "document_id": str(act["document_id"]),
        "version": act["version"],
        "sha256": act["commercial_sha256"],
        "byte_size": len(content),
        "archive_path": "buyer-price.json",
        "media_type": "application/json",
    }, content


def manifest_price_files(*, session, package):
    raw_entries = package.manifest_json.get("entries", [])
    if not isinstance(raw_entries, list) or any(not isinstance(e, dict) for e in raw_entries):
        raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
    entries = [e for e in raw_entries if e.get("kind") == "RELEASED_BUYER_PRICE"]
    if not entries:
        return []
    if len(entries) != 1 or package.manifest_json.get("submission_mode") != "FULL":
        raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
    try:
        release_id = UUID(entries[0]["release_id"])
    except (ValueError, TypeError, KeyError) as error:
        raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED") from error
    entry, content = read_released_price(
        session=session, tenant_id=package.tenant_id, case_id=package.case_id, release_id=release_id
    )
    if entry != entries[0]:
        raise CommandExecutionError("SUBMISSION_MANIFEST_INTEGRITY_FAILED")
    return [(entry["archive_path"], content)]

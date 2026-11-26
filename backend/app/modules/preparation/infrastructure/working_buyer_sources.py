"""Bounded DCE context and exact bytes for non-releaseable working frames."""

from __future__ import annotations

import hashlib
import json

import sqlalchemy as sa

from app.modules.preparation.infrastructure.buyer_docx import DocxFill
from app.modules.preparation.infrastructure.buyer_xlsx import fill_template, xlsx_text
from app.modules.preparation.infrastructure.models import WorkingBuyerResponseRecord
from app.platform.events.dispatcher import CommandExecutionError


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def render_working_xlsx(template, fields):
    fills = tuple(
        DocxFill(
            x.locator,
            x.expected_xml_sha256,
            x.content
            + "\nManques : "
            + x.missing
            + "\nRéférence déclarée : "
            + x.source_note
            + "\nBrouillon de rédaction non libérable — aucune conformité présumée.",
        )
        for x in fields
    )
    return fill_template(template, fills).content


def source_context(session, package, *, require_current=True):
    from app.modules.case.infrastructure.models.case import CaseRecord
    from app.modules.dce.infrastructure.models.dce_extraction import DceDocumentExtractionRecord
    from app.modules.dce.infrastructure.models.dce_rc_analysis import DceRcAnalysisRunRecord
    from app.modules.dce.infrastructure.models.dce_version import (
        DceDocumentRecord,
        DceVersionRecord,
    )

    case = session.scalar(
        sa.select(CaseRecord)
        .where(CaseRecord.tenant_id == package.tenant_id, CaseRecord.id == package.case_id)
        .with_for_update(read=True, nowait=True)
    )
    version = session.scalar(
        sa.select(DceVersionRecord)
        .where(
            DceVersionRecord.tenant_id == package.tenant_id,
            DceVersionRecord.id == package.dce_version_id,
        )
        .with_for_update(read=True, nowait=True)
    )
    if case is None or version is None:
        raise CommandExecutionError("WORKING_BUYER_CONTEXT_UNKNOWN")
    current = (
        case.lifecycle == "ACTIVE"
        and case.dce_freshness == "CURRENT"
        and case.applicable_dce_version_id == package.dce_version_id
        and version.lifecycle == "ADMITTED"
        and version.integrity == "VERIFIED"
    )
    if require_current and not current:
        raise CommandExecutionError("WORKING_BUYER_CONTEXT_UNKNOWN")
    documents = session.scalars(
        sa.select(DceDocumentRecord)
        .where(
            DceDocumentRecord.tenant_id == package.tenant_id,
            DceDocumentRecord.dce_version_id == package.dce_version_id,
        )
        .order_by(DceDocumentRecord.id)
    ).all()
    extractions = session.scalars(
        sa.select(DceDocumentExtractionRecord)
        .where(
            DceDocumentExtractionRecord.tenant_id == package.tenant_id,
            DceDocumentExtractionRecord.dce_version_id == package.dce_version_id,
        )
        .order_by(DceDocumentExtractionRecord.created_at, DceDocumentExtractionRecord.id)
    ).all()
    latest = {}
    for row in extractions:
        prior = latest.get(row.dce_document_id)
        if prior is None or (row.created_at, row.status != "COMPLETED", row.id) > (
            prior.created_at,
            prior.status != "COMPLETED",
            prior.id,
        ):
            latest[row.dce_document_id] = row
    analysis = session.scalar(
        sa.select(DceRcAnalysisRunRecord)
        .where(
            DceRcAnalysisRunRecord.tenant_id == package.tenant_id,
            DceRcAnalysisRunRecord.dce_version_id == package.dce_version_id,
        )
        .order_by(DceRcAnalysisRunRecord.created_at.desc(), DceRcAnalysisRunRecord.id.desc())
        .limit(1)
    )
    from app.modules.dce.infrastructure.models.dce_classification import (
        DceDocumentClassificationRecord,
    )

    classifications = session.scalars(
        sa.select(DceDocumentClassificationRecord)
        .where(
            DceDocumentClassificationRecord.tenant_id == package.tenant_id,
            DceDocumentClassificationRecord.dce_document_id.in_([d.id for d in documents]),
            DceDocumentClassificationRecord.is_current.is_(True),
        )
        .order_by(DceDocumentClassificationRecord.dce_document_id)
    ).all()
    return {
        "current": current,
        "applicable_dce_version_id": str(case.applicable_dce_version_id)
        if case.applicable_dce_version_id
        else None,
        "classifications": [
            {"id": str(c.id), "document_id": str(c.dce_document_id), "family": c.classification}
            for c in classifications
        ],
        "dce_version_id": str(package.dce_version_id),
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "analysis_id": str(analysis.id) if analysis else None,
        "documents": [
            {
                "document_id": str(d.id),
                "sha256": d.sha256,
                "filename": d.original_filename,
                "media_type": d.media_type,
                "extraction_id": str(latest[d.id].id) if d.id in latest else None,
                "state": latest[d.id].status if d.id in latest else "UNKNOWN",
                "reason": latest[d.id].failure_code if d.id in latest else "EXTRACTION_NOT_PROVEN",
            }
            for d in documents
        ],
    }


def working_rows(session, tenant_id, package_id):
    return session.scalars(
        sa.select(WorkingBuyerResponseRecord)
        .where(
            WorkingBuyerResponseRecord.tenant_id == tenant_id,
            WorkingBuyerResponseRecord.package_id == package_id,
        )
        .order_by(
            WorkingBuyerResponseRecord.draft_id,
            WorkingBuyerResponseRecord.version,
            WorkingBuyerResponseRecord.revision,
        )
    ).all()


def read_working_bytes(storage, row):
    raw = storage.read(storage_key=row.storage_key)
    if hashlib.sha256(raw).hexdigest() != row.content_sha256:
        raise CommandExecutionError("WORKING_BUYER_BYTES_UNKNOWN")
    return raw, xlsx_text(raw)


def reread_declared_sources(session, *, package, fields, reader):
    """Verify original bytes, without claiming the declared page/wording is qualified."""
    from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
    from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord

    references = {(field.source_document_id, field.source_sha256) for field in fields}
    for document_id, expected in references:
        row = session.execute(
            sa.select(DceDocumentRecord, DceStagedObjectRecord)
            .join(
                DceStagedObjectRecord,
                sa.and_(
                    DceStagedObjectRecord.tenant_id == DceDocumentRecord.tenant_id,
                    DceStagedObjectRecord.id == DceDocumentRecord.storage_object_id,
                ),
            )
            .where(
                DceDocumentRecord.tenant_id == package.tenant_id,
                DceDocumentRecord.dce_version_id == package.dce_version_id,
                DceDocumentRecord.id == document_id,
            )
            .with_for_update(read=True, nowait=True)
        ).one_or_none()
        if row is None:
            raise CommandExecutionError("WORKING_BUYER_SOURCE_UNKNOWN")
        document, staged = row
        if (
            document.sha256 != expected
            or staged.sha256 != expected
            or staged.state != "CONSUMED"
            or staged.consumed_by_dce_version_id != package.dce_version_id
        ):
            raise CommandExecutionError("WORKING_BUYER_SOURCE_UNKNOWN")
        try:
            raw = reader.read_source_document_bytes(
                storage_key=staged.storage_key, max_bytes=20_000_000
            )
        except (OSError, ValueError, CommandExecutionError) as error:
            raise CommandExecutionError("WORKING_BUYER_SOURCE_UNKNOWN") from error
        if hashlib.sha256(raw).hexdigest() != expected:
            raise CommandExecutionError("WORKING_BUYER_SOURCE_UNKNOWN")

"""Resume native deterministic DCE processing from durable admission events."""

from __future__ import annotations

import asyncio
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from app.bootstrap.application import AppRuntime
from app.modules.dce.application.analysis import DceRcAnalysisService
from app.modules.dce.application.classification import DceDocumentClassificationService
from app.modules.dce.application.extraction import DceDocumentExtractionService
from app.modules.dce.application.requirements import DceRequirementsService
from app.modules.dce.infrastructure.extraction_factory import build_dce_document_extraction_service
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.dce.infrastructure.quarantine import LocalQuarantineStorageAdapter
from app.platform.persistence.models import DomainEventRecord, ProcessInboxRecord, TenantRecord

PROCESS = "dce-deterministic-processing-v1"
MAX_ATTEMPTS = 3
logger = logging.getLogger(__name__)


async def process_version(
    *,
    tenant_id: UUID,
    version_id: UUID,
    document_ids: list[UUID],
    extraction: DceDocumentExtractionService,
    classification: DceDocumentClassificationService,
    analysis: DceRcAnalysisService,
    requirements: DceRequirementsService,
) -> None:
    for document_id in document_ids:
        await extraction.extract(tenant_id=tenant_id, dce_document_id=document_id)
    classification.classify(tenant_id=tenant_id, dce_version_id=version_id)
    receipt = analysis.analyze(tenant_id=tenant_id, dce_version_id=version_id)
    refs = [ref for ref in receipt.aggregate_refs if ref["aggregate_type"] == "DCE_RC_ANALYSIS"]
    if len(refs) != 1:
        raise ValueError("ANALYSIS_RECEIPT_REQUIRED")
    requirements.materialize(
        tenant_id=tenant_id,
        dce_version_id=version_id,
        dce_rc_analysis_id=UUID(str(refs[0]["aggregate_id"])),
    )


class DceProcessingWorker:
    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session],
        runtime: AppRuntime,
        storage: LocalQuarantineStorageAdapter,
    ) -> None:
        self.sessions = session_factory
        self.extraction = build_dce_document_extraction_service(
            session_factory=session_factory, dispatcher=runtime.dispatcher, storage=storage
        )
        self.classification = DceDocumentClassificationService(
            session_factory=session_factory, dispatcher=runtime.dispatcher
        )
        self.analysis = DceRcAnalysisService(
            session_factory=session_factory, dispatcher=runtime.dispatcher
        )
        self.requirements = DceRequirementsService(
            session_factory=session_factory, dispatcher=runtime.dispatcher
        )

    async def run_once(self) -> str:
        # A locked admission event excludes other workers; a crash releases the lock.
        # Native commands commit separately and replay exactly if inbox completion was lost.
        with self.sessions.begin() as session:
            terminal = (
                sa.select(ProcessInboxRecord.id)
                .where(
                    ProcessInboxRecord.tenant_id == DomainEventRecord.tenant_id,
                    ProcessInboxRecord.event_id == DomainEventRecord.id,
                    ProcessInboxRecord.process_name == PROCESS,
                    ProcessInboxRecord.status.in_(("SUCCEEDED", "FAILED")),
                )
                .exists()
            )
            event = session.scalar(
                sa.select(DomainEventRecord)
                .join(TenantRecord, TenantRecord.id == DomainEventRecord.tenant_id)
                .where(
                    TenantRecord.lifecycle == "ACTIVE",
                    DomainEventRecord.event_type == "DCE_VERSION_REGISTERED",
                    DomainEventRecord.aggregate_type == "DCE_VERSION",
                    ~terminal,
                )
                .order_by(DomainEventRecord.occurred_at, DomainEventRecord.id)
                .limit(1)
                .with_for_update(of=DomainEventRecord, skip_locked=True)
            )
            if event is None:
                return "IDLE"
            # SHARE permits native FK writes while serializing tenant suspension with this act.
            lifecycle = session.scalar(
                sa.select(TenantRecord.lifecycle)
                .where(
                    TenantRecord.id == event.tenant_id,
                )
                .with_for_update(read=True)
            )
            if lifecycle != "ACTIVE":
                return "IDLE"
            inbox = session.scalar(
                sa.select(ProcessInboxRecord).where(
                    ProcessInboxRecord.tenant_id == event.tenant_id,
                    ProcessInboxRecord.event_id == event.id,
                    ProcessInboxRecord.process_name == PROCESS,
                )
            )
            if inbox is None:
                inbox = ProcessInboxRecord(
                    id=uuid4(),
                    tenant_id=event.tenant_id,
                    event_id=event.id,
                    process_name=PROCESS,
                    status="PROCESSING",
                    attempt_count=0,
                )
                session.add(inbox)
            inbox.status = "PROCESSING"
            inbox.attempt_count += 1
            # Tenant and aggregate identity come from the durable envelope, never payload text.
            version = session.scalar(
                sa.select(DceVersionRecord).where(
                    DceVersionRecord.tenant_id == event.tenant_id,
                    DceVersionRecord.id == event.aggregate_id,
                )
            )
            if (
                version is None
                or version.lifecycle != "ADMITTED"
                or version.integrity != "VERIFIED"
            ):
                inbox.status = "SUCCEEDED"
                inbox.last_error_code = "SOURCE_NOT_CURRENT_OR_VERIFIED"
                inbox.completed_at = datetime.now(tz=UTC)
                return "SKIPPED"
            documents = list(
                session.scalars(
                    sa.select(DceDocumentRecord.id)
                    .where(
                        DceDocumentRecord.tenant_id == event.tenant_id,
                        DceDocumentRecord.dce_version_id == version.id,
                    )
                    .order_by(DceDocumentRecord.id)
                    .limit(101)
                )
            )
            try:
                if not 1 <= len(documents) <= 100:
                    raise ValueError("DOCUMENT_LIMIT")
                await process_version(
                    tenant_id=event.tenant_id,
                    version_id=version.id,
                    document_ids=documents,
                    extraction=self.extraction,
                    classification=self.classification,
                    analysis=self.analysis,
                    requirements=self.requirements,
                )
            except Exception:
                inbox.status = "FAILED" if inbox.attempt_count >= MAX_ATTEMPTS else "RETRY"
                inbox.last_error_code = "DCE_PROCESSING_FAILED"
                return inbox.status
            inbox.status = "SUCCEEDED"
            inbox.last_error_code = None
            inbox.completed_at = datetime.now(tz=UTC)
            return "SUCCEEDED"


async def serve() -> None:
    engine = sa.create_engine(os.environ["SMART_AO_DATABASE_URL"], pool_pre_ping=True)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    worker = DceProcessingWorker(
        session_factory=sessions,
        runtime=AppRuntime.create(session_factory=sessions),
        storage=LocalQuarantineStorageAdapter(
            root=Path(os.getenv("SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"))
        ),
    )
    try:
        while True:
            try:
                result = await worker.run_once()
                if result in {"FAILED", "RETRY"}:
                    logger.warning("DCE_PROCESSING_%s", result)
            except Exception:
                logger.error("DCE_PROCESSING_UNAVAILABLE")
            await asyncio.sleep(10)
    finally:
        engine.dispose()


if __name__ == "__main__":
    asyncio.run(serve())

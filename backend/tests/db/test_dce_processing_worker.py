import asyncio
from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.bootstrap.application import AppRuntime
from app.modules.dce.infrastructure.models.dce_extraction import DceDocumentExtractionRecord
from app.modules.dce.infrastructure.models.dce_requirements import DceRequirementRecord
from app.modules.dce.infrastructure.models.dce_version import DceVersionRecord
from app.modules.dce.infrastructure.quarantine import LocalQuarantineStorageAdapter
from app.platform.persistence.models import DomainEventRecord, ProcessInboxRecord
from app.workers import dce_processing
from tests.application.test_dce_rc_analysis import _seed_admitted_document

pytestmark = pytest.mark.db


def worker_with_source(session_factory, tmp_path):
    storage = LocalQuarantineStorageAdapter(root=tmp_path)
    tenant, document, version = _seed_admitted_document(
        session_factory,
        storage=storage,
        source_bytes="Règlement de la consultation.\nLot 1 : le DC1 est obligatoire.".encode(),
    )
    event_id = uuid4()
    with session_factory.begin() as s:
        s.add(
            DomainEventRecord(
                id=event_id,
                tenant_id=tenant,
                aggregate_type="DCE_VERSION",
                aggregate_id=version,
                aggregate_revision=1,
                event_type="DCE_VERSION_REGISTERED",
                payload_version=1,
                payload_json={"tenant_id": str(uuid4()), "dce_version_id": str(uuid4())},
            )
        )
    worker = dce_processing.DceProcessingWorker(
        session_factory=session_factory,
        runtime=AppRuntime.create(session_factory=session_factory),
        storage=storage,
    )
    return worker, tenant, version, event_id


def test_real_original_becomes_sourced_requirements_once_and_restart_is_idle(
    session_factory, tmp_path
):
    worker, tenant, version, event = worker_with_source(session_factory, tmp_path)
    assert asyncio.run(worker.run_once()) == "SUCCEEDED"
    assert asyncio.run(worker.run_once()) == "IDLE"
    with session_factory() as s:
        extractions = list(
            s.scalars(
                sa.select(DceDocumentExtractionRecord).where(
                    DceDocumentExtractionRecord.tenant_id == tenant
                )
            )
        )
        requirements = list(
            s.scalars(
                sa.select(DceRequirementRecord).where(DceRequirementRecord.tenant_id == tenant)
            )
        )
        inbox = s.scalar(sa.select(ProcessInboxRecord).where(ProcessInboxRecord.event_id == event))
        assert len(extractions) == 1 and extractions[0].tenant_id == tenant
        assert requirements and all(
            r.tenant_id == tenant and r.dce_version_id == version for r in requirements
        )
        assert inbox.status == "SUCCEEDED" and inbox.attempt_count == 1


def test_partial_processing_then_lost_completion_replays_native_commands_without_duplicates(
    session_factory, tmp_path, monkeypatch
):
    worker, tenant, version, event = worker_with_source(session_factory, tmp_path)
    real = dce_processing.process_version

    async def interrupted(**kwargs):
        await real(**kwargs)
        raise OSError("PRIVATE_FAILURE_DETAIL")

    monkeypatch.setattr(dce_processing, "process_version", interrupted)
    assert asyncio.run(worker.run_once()) == "RETRY"
    with session_factory() as s:
        before = list(
            s.scalars(
                sa.select(DceRequirementRecord.id).where(DceRequirementRecord.tenant_id == tenant)
            )
        )
    monkeypatch.setattr(dce_processing, "process_version", real)
    assert asyncio.run(worker.run_once()) == "SUCCEEDED"
    with session_factory() as s:
        assert set(
            s.scalars(
                sa.select(DceRequirementRecord.id).where(DceRequirementRecord.tenant_id == tenant)
            )
        ) == set(before)
        assert (
            len(
                list(
                    s.scalars(
                        sa.select(DceDocumentExtractionRecord).where(
                            DceDocumentExtractionRecord.tenant_id == tenant
                        )
                    )
                )
            )
            == 1
        )
        row = s.scalar(sa.select(ProcessInboxRecord).where(ProcessInboxRecord.event_id == event))
        assert row.attempt_count == 2 and row.last_error_code is None


def test_failure_is_bounded_and_does_not_store_exception_details(
    session_factory, tmp_path, monkeypatch
):
    worker, _, _, event = worker_with_source(session_factory, tmp_path)

    async def broken(**kwargs):
        raise OSError("PRIVATE_FAILURE_DETAIL")

    monkeypatch.setattr(dce_processing, "process_version", broken)
    assert [asyncio.run(worker.run_once()) for _ in range(4)] == [
        "RETRY",
        "RETRY",
        "FAILED",
        "IDLE",
    ]
    with session_factory() as s:
        row = s.scalar(sa.select(ProcessInboxRecord).where(ProcessInboxRecord.event_id == event))
        assert row.last_error_code == "DCE_PROCESSING_FAILED" and row.attempt_count == 3


def test_superseded_version_is_not_processed_as_current(session_factory, tmp_path):
    worker, tenant, version, _ = worker_with_source(session_factory, tmp_path)
    with session_factory.begin() as s:
        s.get(DceVersionRecord, version).lifecycle = "SUPERSEDED"
    assert asyncio.run(worker.run_once()) == "SKIPPED"
    with session_factory() as s:
        assert not list(
            s.scalars(
                sa.select(DceDocumentExtractionRecord).where(
                    DceDocumentExtractionRecord.tenant_id == tenant
                )
            )
        )


def test_two_workers_do_not_process_the_same_admission_concurrently(
    session_factory, tmp_path, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    worker, _, _, _ = worker_with_source(session_factory, tmp_path)
    entered, release = Event(), Event()
    real = dce_processing.process_version

    async def delayed(**kwargs):
        entered.set()
        assert release.wait(timeout=5)
        await real(**kwargs)

    monkeypatch.setattr(dce_processing, "process_version", delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(lambda: asyncio.run(worker.run_once()))
        try:
            assert entered.wait(timeout=5)
            assert asyncio.run(worker.run_once()) == "IDLE"
        finally:
            release.set()
        assert future.result(timeout=10) == "SUCCEEDED"


def test_suspended_tenant_is_not_processed(session_factory, tmp_path):
    from app.platform.persistence.models import TenantRecord

    worker, tenant, _, event = worker_with_source(session_factory, tmp_path)
    with session_factory.begin() as s:
        s.get(TenantRecord, tenant).lifecycle = "SUSPENDED"
    assert asyncio.run(worker.run_once()) == "IDLE"
    with session_factory() as s:
        assert not list(
            s.scalars(
                sa.select(DceDocumentExtractionRecord).where(
                    DceDocumentExtractionRecord.tenant_id == tenant
                )
            )
        )
        assert (
            s.scalar(sa.select(ProcessInboxRecord).where(ProcessInboxRecord.event_id == event))
            is None
        )


def test_tenant_suspension_serializes_with_the_native_processing_act(
    session_factory, tmp_path, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from app.platform.persistence.models import TenantRecord

    worker, tenant, _, _ = worker_with_source(session_factory, tmp_path)
    entered, release, requested = Event(), Event(), Event()
    real = dce_processing.process_version

    async def delayed(**kwargs):
        entered.set()
        assert release.wait(timeout=5)
        await real(**kwargs)

    def suspend():
        with session_factory.begin() as s:
            requested.set()
            s.execute(
                sa.update(TenantRecord)
                .where(TenantRecord.id == tenant)
                .values(lifecycle="SUSPENDED")
            )

    monkeypatch.setattr(dce_processing, "process_version", delayed)
    with ThreadPoolExecutor(max_workers=2) as pool:
        running = pool.submit(lambda: asyncio.run(worker.run_once()))
        try:
            assert entered.wait(timeout=5)
            suspension = pool.submit(suspend)
            assert requested.wait(timeout=5)
            assert not suspension.done()
            with pytest.raises(TimeoutError):
                suspension.result(timeout=0.1)
        finally:
            release.set()
        assert running.result(timeout=10) == "SUCCEEDED"
        suspension.result(timeout=5)
    assert asyncio.run(worker.run_once()) == "IDLE"

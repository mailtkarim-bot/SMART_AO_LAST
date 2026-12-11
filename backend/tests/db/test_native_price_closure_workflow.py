"""Native XLSX packets reach the existing HTTP operational and closure recipe."""

from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
from uuid import uuid4

import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord
from app.modules.membership.application.buyer_price_drafts import PatronBuyerPriceDraftService
from app.modules.membership.application.native_buyer_price import (
    GenerateNativeBuyerPriceCommand,
    ReleaseNativeBuyerPriceCommand,
)
from app.modules.membership.infrastructure.buyer_price_drafts import SqlAlchemyBuyerPriceDraftReader
from app.modules.membership.infrastructure.native_buyer_price import (
    GenerateNativeBuyerPriceHandler,
    ReleaseNativeBuyerPriceHandler,
    SqlAlchemyNativeBuyerPriceReader,
)
from app.modules.membership.infrastructure.native_price_xlsx import inspect_native_price
from app.modules.pricing.infrastructure.models.financial import (
    FinancialReportLineRecord,
    FinancialReportSnapshotRecord,
)
from app.modules.submission.application.service import SubmissionPackageService
from app.platform.events.dispatcher import CommandDispatcher
from app.platform.security.authorization import AuthorizationPolicy
from tests.application.test_native_price_xlsx import template
from tests.db.test_l11_private_cash_closure import (
    test_repriced_changes_reach_closure_without_exposing_private_cash as run_closure,
)
from tests.db.test_native_buyer_price import Storage


def test_native_price_follows_exact_handover_changes_and_closure(
    session_factory, tmp_path, monkeypatch
):
    raw = template()
    digest = sha256(raw).hexdigest()
    storage = Storage(raw)
    original = SubmissionPackageService.prepare
    releases, templates = {}, {}
    commands: dict = {}
    region = next(r for r in inspect_native_price(raw)["regions"] if r["locator"] == "Prix!G2")
    service = PatronBuyerPriceDraftService(
        reader=SqlAlchemyBuyerPriceDraftReader(session_factory),
        native_reader=SqlAlchemyNativeBuyerPriceReader(session_factory, storage),
        dispatcher=CommandDispatcher(
            session_factory=session_factory,
            handlers={
                "GenerateNativeBuyerPrice": GenerateNativeBuyerPriceHandler(storage),
                "ReleaseNativeBuyerPrice": ReleaseNativeBuyerPriceHandler(),
            },
        ),
        policy=AuthorizationPolicy(),
    )

    def prepare(self, *, actor, command, now):
        if command.command_id in commands:
            return original(self, actor=actor, command=commands[command.command_id], now=now)
        # Only substitute the price fixture; all downstream HTTP handlers remain real.
        with session_factory.begin() as s:
            from app.modules.preparation.infrastructure.models import PreparationPackageRecord

            preparation = s.get(PreparationPackageRecord, command.preparation_package_id)
            case = s.get(CaseRecord, preparation.case_id)
            case_id, case_revision, version_id = (
                case.id,
                case.aggregate_revision,
                case.applicable_dce_version_id,
            )
            report = s.scalar(
                sa.select(FinancialReportSnapshotRecord)
                .where(
                    FinancialReportSnapshotRecord.tenant_id == actor.tenant_id,
                    FinancialReportSnapshotRecord.case_id == case_id,
                    FinancialReportSnapshotRecord.state == "PUBLISHED",
                )
                .order_by(FinancialReportSnapshotRecord.published_at.desc())
                .limit(1)
            )
            if report is None:
                return original(self, actor=actor, command=command, now=now)
            report_id, report_revision = report.id, report.aggregate_revision
            line = s.scalar(
                sa.select(FinancialReportLineRecord)
                .where(
                    FinancialReportLineRecord.tenant_id == actor.tenant_id,
                    FinancialReportLineRecord.snapshot_id == report_id,
                    FinancialReportLineRecord.category == "SALES",
                )
                .order_by(FinancialReportLineRecord.id)
                .limit(1)
            )
            unit = Decimal(line.amount_minor) / Decimal(line.quantity_decimal)
            assert unit == int(unit)
            line_id = line.id
            if version_id not in templates:
                staged, document = uuid4(), uuid4()
                from app.modules.dce.infrastructure.models.dce_version import DceVersionRecord

                version = s.get(DceVersionRecord, version_id)
                s.add(
                    DceStagedObjectRecord(
                        id=staged,
                        tenant_id=actor.tenant_id,
                        consultation_id=version.consultation_id,
                        storage_key=f"fixture-native/{staged}",
                        original_filename="DPGF.xlsx",
                        expected_byte_size=len(raw),
                        actual_byte_size=len(raw),
                        sha256=digest,
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        source_channel="TEST",
                        state="CONSUMED",
                        scan_verdict="CLEAN",
                        scanner_name="fixture",
                        scanner_signature_version="fixture",
                        scanned_at=now,
                        expires_at=now + timedelta(days=1),
                        consumed_by_dce_version_id=version_id,
                        consumed_at=now,
                    )
                )
                s.flush()
                s.add(
                    DceDocumentRecord(
                        id=document,
                        tenant_id=actor.tenant_id,
                        dce_version_id=version_id,
                        storage_object_id=staged,
                        storage_key=f"fixture-native/{staged}",
                        original_filename="DPGF.xlsx",
                        byte_size=len(raw),
                        sha256=digest,
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        received_from="Native XLSX fixture",
                    )
                )
                templates[version_id] = dict(
                    document_id=document, dce_version_id=version_id, sha256=digest
                )
        if report_id not in releases:
            generate = GenerateNativeBuyerPriceCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                case_id=case_id,
                document_id=uuid4(),
                expected_version=0,
                expected_case_revision=case_revision,
                report_id=report_id,
                expected_report_revision=report_revision,
                template=templates[version_id],
                items=[
                    dict(
                        source_line_id=line_id,
                        lot_reference="1",
                        buyer_label="Prix déclaré fixture",
                        amount_is_ht=True,
                        unit_price_ht_minor=int(unit),
                    )
                ],
                bindings=[
                    dict(
                        locator=region["locator"],
                        expected_xml_sha256=region["expected_xml_sha256"],
                        source_line_id=line_id,
                        value_kind="UNIT_PRICE_HT",
                    )
                ],
            )
            service.execute_native(actor=actor, command=generate, now=now)
            view = service.native_artifact(
                actor=actor, case_id=case_id, artifact_id=generate.command_id, now=now
            )
            assert view["missing"] == []
            release = ReleaseNativeBuyerPriceCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                case_id=case_id,
                artifact_id=generate.command_id,
                expected_case_revision=case_revision,
                expected_private_sha256=view["source_sha256"],
                expected_commercial_sha256=view["sha256"],
                human_confirmed=True,
                justification="Relecture propre du XLSX fixture, pas un acte réel.",
            )
            service.execute_native(actor=actor, command=release, now=now)
            releases[report_id] = release.command_id
        command = command.model_copy(update={"buyer_price_release_id": releases[report_id]})
        commands[command.command_id] = command
        return original(self, actor=actor, command=command, now=now)

    monkeypatch.setattr(SubmissionPackageService, "prepare", prepare)
    run_closure(session_factory, tmp_path, monkeypatch)
    assert len(releases) == 2

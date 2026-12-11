import zipfile
from datetime import timedelta
from hashlib import sha256
from io import BytesIO
from uuid import UUID, uuid4

import pytest
from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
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
from app.modules.submission.application.commands import (
    AuthorizeSubmissionPackageCommand,
    PrepareSubmissionPackageCommand,
)
from app.platform.events.dispatcher import CommandDispatcher, CommandExecutionError
from app.platform.security.authorization import AuthorizationPolicy
from app.platform.security.models import TenantMembershipRecord
from tests.application.test_native_price_xlsx import template
from tests.application.test_submission_package import (
    NOW,
    _prepare_generated_document,
)
from tests.application.test_submission_package import (
    services as services,
)
from tests.db.test_native_buyer_price import Storage


def test_native_workbook_reaches_exact_zip_and_rebuild_requires_fresh_release_and_p5(
    services, session_factory
):
    preparation_service, submission = services
    raw = template()
    sha = sha256(raw).hexdigest()
    storage = Storage(raw)
    doc_id = uuid4()
    source: dict[str, object] = {}

    def attach(actor, case_id, version_id):
        with session_factory.begin() as s:
            version = s.get(DceVersionRecord, version_id)
            staged = uuid4()
            s.add(
                DceStagedObjectRecord(
                    id=staged,
                    tenant_id=actor.tenant_id,
                    consultation_id=version.consultation_id,
                    storage_key=f"native/{staged}",
                    original_filename="DPGF.xlsx",
                    expected_byte_size=len(raw),
                    actual_byte_size=len(raw),
                    sha256=sha,
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    source_channel="TEST",
                    state="CONSUMED",
                    scan_verdict="CLEAN",
                    scanner_name="fixture",
                    scanner_signature_version="fixture",
                    scanned_at=NOW,
                    expires_at=NOW + timedelta(days=1),
                    consumed_by_dce_version_id=version_id,
                    consumed_at=NOW,
                )
            )
            s.flush()
            s.add(
                DceDocumentRecord(
                    id=doc_id,
                    tenant_id=actor.tenant_id,
                    dce_version_id=version_id,
                    storage_object_id=staged,
                    storage_key=f"native/{staged}",
                    original_filename="DPGF.xlsx",
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    byte_size=len(raw),
                    sha256=sha,
                    received_from="Buyer fixture",
                )
            )
        source.update(document_id=doc_id, dce_version_id=version_id, sha256=sha)

    actor, preparation, case = _prepare_generated_document(
        services, session_factory, template_setup=attach
    )
    from app.modules.case.infrastructure.models.case import CaseRecord

    with session_factory.begin() as s:
        case_record = s.get(CaseRecord, case)
        case_record.scope_kind = "MULTI_LOT"
        case_record.scope_json = {"lot_numbers": ["1"]}
    report_id, line_id = uuid4(), uuid4()
    with session_factory.begin() as s:
        member = s.get(TenantMembershipRecord, actor.membership_id)
        member.role = "PATRON_ADMIN"
        report = FinancialReportSnapshotRecord(
            id=report_id,
            tenant_id=actor.tenant_id,
            case_id=case,
            state="DRAFT",
            currency_code="EUR",
            ruleset_version=1,
            aggregate_revision=2,
            calculated_at=NOW,
            sales_total_minor=2000,
            direct_cost_total_minor=0,
            overhead_total_minor=0,
            subcontracting_total_minor=0,
            contingency_total_minor=0,
            gross_margin_minor=2000,
            gross_margin_rate_bps=10000,
            forecast_cashflow_minor=2000,
        )
        s.add(report)
        s.flush()
        s.add(
            FinancialReportLineRecord(
                id=line_id,
                tenant_id=actor.tenant_id,
                snapshot_id=report_id,
                category="SALES",
                label="PRIVATE_MARGIN_SOURCE_LABEL",
                quantity_decimal="2",
                unit="u",
                amount_minor=2000,
            )
        )
        s.flush()
        report.state = "PUBLISHED"
        report.published_at = NOW
    dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            "GenerateNativeBuyerPrice": GenerateNativeBuyerPriceHandler(storage),
            "ReleaseNativeBuyerPrice": ReleaseNativeBuyerPriceHandler(),
        },
    )
    prices = PatronBuyerPriceDraftService(
        reader=SqlAlchemyBuyerPriceDraftReader(session_factory),
        native_reader=SqlAlchemyNativeBuyerPriceReader(session_factory, storage),
        dispatcher=dispatcher,
        policy=AuthorizationPolicy(),
    )
    regions = {r["locator"]: r for r in inspect_native_price(raw)["regions"]}
    document_id = uuid4()

    def native(version, cell):
        region = regions["Prix!" + cell]
        with session_factory() as s:
            from app.modules.case.infrastructure.models.case import CaseRecord

            rev = s.get(CaseRecord, case).aggregate_revision
        command = GenerateNativeBuyerPriceCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            case_id=case,
            document_id=document_id,
            expected_version=version - 1,
            expected_case_revision=rev,
            report_id=report_id,
            expected_report_revision=2,
            template=source,
            items=[
                dict(
                    source_line_id=line_id,
                    lot_reference="1",
                    buyer_label="Prestation",
                    amount_is_ht=True,
                    unit_price_ht_minor=1000,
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
        prices.execute_native(actor=actor, command=command, now=NOW)
        view = prices.native_artifact(
            actor=actor, case_id=case, artifact_id=command.command_id, now=NOW
        )
        release = ReleaseNativeBuyerPriceCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            case_id=case,
            artifact_id=command.command_id,
            expected_case_revision=rev,
            expected_private_sha256=view["source_sha256"],
            expected_commercial_sha256=view["sha256"],
            human_confirmed=True,
            justification="Native workbook exact review fixture",
        )
        prices.execute_native(actor=actor, command=release, now=NOW)
        return (
            release.command_id,
            view,
            prices.native_file(actor=actor, case_id=case, artifact_id=command.command_id, now=NOW)[
                0
            ],
        )

    def package(release):
        command = PrepareSubmissionPackageCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            preparation_package_id=preparation,
            expected_preparation_revision=3,
            buyer_price_release_id=release,
        )
        r = submission.prepare(actor=actor, command=command, now=NOW)
        id = UUID(r.aggregate_refs[0]["aggregate_id"])
        return id, submission.read_manifest(actor=actor, submission_package_id=id, now=NOW)

    def authorize(id, manifest):
        submission.authorize(
            actor=actor,
            now=NOW,
            command=AuthorizeSubmissionPackageCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                authorization_id=uuid4(),
                submission_package_id=id,
                expected_package_version=manifest["package_version"],
                expected_manifest_sha256=manifest["manifest_sha256"],
                rationale="New exact P5 fixture",
            ),
        )

    r1, v1, b1 = native(1, "G2")
    p1, m1 = package(r1)
    assert m1["authorization_status"] == "NOT_AUTHORIZED"
    with pytest.raises(CommandExecutionError):
        submission.export(actor=actor, submission_package_id=p1, now=NOW)
    authorize(p1, m1)
    z1 = submission.export(actor=actor, submission_package_id=p1, now=NOW)
    with zipfile.ZipFile(BytesIO(z1)) as z:
        assert z.read("buyer-price.xlsx") == b1 and "buyer-price.json" not in z.namelist()
        assert sha256(z.read("buyer-price.xlsx")).hexdigest() == v1["sha256"]
    options = submission.list_price_releases(
        actor=actor, preparation_package_id=preparation, now=NOW
    )
    assert str(r1) in [r["release_id"] for r in options["items"]]
    # P7 binds the exact authorized native packet, never its financial content.
    from app.modules.patron_action.application.case_handover import (
        CaseHandoverService,
        case_handover_handlers,
    )
    from app.modules.patron_action.application.handover_commands import (
        RecordCaseHandoverSnapshotCommand,
    )
    from app.modules.patron_action.application.outcome import (
        CaseOutcomeService,
        case_outcome_handlers,
    )
    from app.modules.patron_action.application.outcome_commands import RecordCaseOutcomeCommand
    from app.modules.patron_action.infrastructure.handover_reader import (
        SqlAlchemyCaseHandoverReader,
    )

    handover_dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            **case_outcome_handlers(),
            **case_handover_handlers(storage=preparation_service._storage),
        },
    )
    handover = CaseHandoverService(
        dispatcher=handover_dispatcher,
        reader=SqlAlchemyCaseHandoverReader(session_factory, storage=preparation_service._storage),
        policy=AuthorizationPolicy(),
        storage=preparation_service._storage,
    )
    outcome_id = uuid4()
    CaseOutcomeService(
        dispatcher=handover_dispatcher,
        session_factory=session_factory,
        policy=AuthorizationPolicy(),
    ).execute(
        actor=actor,
        now=NOW,
        command=RecordCaseOutcomeCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            outcome_id=outcome_id,
            case_id=case,
            lot_reference=m1["manifest"]["scope"]["lot_numbers"][0],
            outcome="WON",
            source_locator="fixture://native/award",
        ),
    )

    def publish(identifier):
        command = RecordCaseHandoverSnapshotCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            snapshot_id=uuid4(),
            case_id=case,
            outcome_id=outcome_id,
            submission_package_id=identifier,
        )
        handover.record(actor=actor, now=NOW, command=command)
        return handover.read(actor=actor, case_id=case, now=NOW)[0]

    h1 = publish(p1)
    assert "OFFER_PACKAGE_REVIEW_REQUIRED" not in h1.source_reasons
    assert str(r1) not in str(h1.snapshot_json) and str(report_id) not in str(h1.snapshot_json)

    r2, v2, b2 = native(2, "G3")
    assert (
        b2 != b1
        and prices.native_artifact(
            actor=actor, case_id=case, artifact_id=UUID(v1["artifact_id"]), now=NOW
        )["source_state"]
        != "CURRENT"
    )
    with pytest.raises(CommandExecutionError):
        submission.export(actor=actor, submission_package_id=p1, now=NOW)
    stale_handover = handover.read(actor=actor, case_id=case, now=NOW)[0]
    assert "OFFER_PACKAGE_REVIEW_REQUIRED" in stale_handover.source_reasons
    assert stale_handover.view_sha256 != h1.view_sha256
    from app.modules.pricing.infrastructure.operational_change_sources import context_state

    with session_factory() as session:
        state, reasons = context_state(
            session,
            tenant_id=actor.tenant_id,
            case_id=case,
            context={"handover_snapshot_id": str(h1.id), "expected_view_sha256": h1.view_sha256},
            storage=preparation_service._storage,
        )
    assert state == "REVIEW_REQUIRED" and "OFFER_PACKAGE_REVIEW_REQUIRED" in reasons
    assert str(r1) not in str(reasons) and str(report_id) not in str(reasons)
    with pytest.raises(CommandExecutionError, match="HANDOVER_OFFER_PACKAGE_REVIEW_REQUIRED"):
        publish(p1)
    p2, m2 = package(r2)
    assert (
        m2["manifest_sha256"] != m1["manifest_sha256"]
        and m2["authorization_status"] == "NOT_AUTHORIZED"
    )
    authorize(p2, m2)
    with zipfile.ZipFile(
        BytesIO(submission.export(actor=actor, submission_package_id=p2, now=NOW))
    ) as z:
        assert z.read("buyer-price.xlsx") == b2
    control = submission.read_final_control(actor=actor, submission_package_id=p2, now=NOW)
    price = next(f for f in control.files if f.archive_path == "buyer-price.xlsx")
    assert price.presence == "VERIFIED_SOURCE" and "spreadsheetml" in price.media_type
    assert control.conformity == "UNKNOWN" and control.external_submission == "NOT_PERFORMED"

    h2 = publish(p2)
    assert h2.id != h1.id and h2.manifest_sha256 == m2["manifest_sha256"]
    assert h2.receipts == ()
    assert "OFFER_PACKAGE_REVIEW_REQUIRED" not in h2.source_reasons
    assert str(r2) not in str(h2.snapshot_json) and str(report_id) not in str(h2.snapshot_json)

"""A working buyer frame is exact wording, never evidence of release."""

import io
from hashlib import sha256
from typing import cast

import pytest
from app.modules.preparation.application.working_buyer_commands import WorkingXlsxField
from app.modules.preparation.infrastructure.buyer_xlsx import inspect_template
from app.modules.preparation.infrastructure.working_buyer_sources import render_working_xlsx
from openpyxl import Workbook, load_workbook


def workbook():
    book = Workbook()
    sheet = book.active
    sheet.title = "CRT"
    sheet["A1"] = "Consigne acheteur à conserver"
    sheet["D6"].number_format = "@"
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def test_working_frame_contains_literal_proposal_missing_and_declared_source():
    original = workbook()
    region = next(r for r in inspect_template(original) if r.locator.endswith("!D6"))
    field = WorkingXlsxField(
        locator=region.locator,
        expected_xml_sha256=region.xml_sha256,
        content="  =Proposition à relire  ",
        missing="Équipe non fournie",
        source_note="CCTP · page 4",
    )
    raw = render_working_xlsx(original, [field])
    result = load_workbook(io.BytesIO(raw))
    assert result.active["A1"].value == "Consigne acheteur à conserver"
    assert result.active["D6"].data_type == "s"
    assert result.active["D6"].value.startswith("  =Proposition à relire  \n")
    assert "Équipe non fournie" in result.active["D6"].value
    assert "non libérable" in result.active["D6"].value
    assert "CCTP · page 4" in result.active["D6"].value
    assert sha256(original).digest() != sha256(raw).digest()


def test_working_field_requires_visible_missing_and_rejects_private_financial_wording():
    for missing, content in [("", "Méthode"), ("UNKNOWN", "Notre marge interne est de 20 %")]:
        with pytest.raises(ValueError):
            WorkingXlsxField(
                locator="CRT!D6",
                expected_xml_sha256="0" * 64,
                content=content,
                missing=missing,
                source_note="CCTP · page 4",
            )


def test_declared_reference_bytes_are_reread_and_changed_bytes_refused():
    from types import SimpleNamespace
    from uuid import uuid4

    from app.modules.preparation.infrastructure.working_buyer_sources import reread_declared_sources
    from app.platform.events.dispatcher import CommandExecutionError

    original = b"Source exacte"
    document_id, version_id = uuid4(), uuid4()
    field = WorkingXlsxField(
        locator="CRT!D6",
        expected_xml_sha256="a" * 64,
        content="Proposition",
        missing="Équipe inconnue",
        source_note="Page 4",
        source_document_id=document_id,
        source_sha256=sha256(original).hexdigest(),
    )
    document = SimpleNamespace(sha256=field.source_sha256)
    staged = SimpleNamespace(
        sha256=field.source_sha256,
        state="CONSUMED",
        consumed_by_dce_version_id=version_id,
        storage_key="source",
    )
    session = SimpleNamespace(
        execute=lambda query: SimpleNamespace(one_or_none=lambda: (document, staged))
    )
    package = SimpleNamespace(tenant_id=uuid4(), dce_version_id=version_id)
    calls = []

    def read_source_bytes(**kwargs):
        calls.append(kwargs)
        return original

    reader = SimpleNamespace(read_source_document_bytes=read_source_bytes)
    reread_declared_sources(session, package=package, fields=[field, field], reader=reader)
    assert len(calls) == 1
    reader.read_source_document_bytes = lambda **kw: b"Source remplacee"
    with pytest.raises(CommandExecutionError, match="WORKING_BUYER_SOURCE_UNKNOWN"):
        reread_declared_sources(session, package=package, fields=[field], reader=reader)


def test_working_http_contract_routes_can_be_registered():
    from types import SimpleNamespace

    from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
    from app.interfaces.http.routes.preparation import build_preparation_review_router
    from app.modules.preparation.application.review import PreparationReviewService

    router = build_preparation_review_router(
        service=cast(PreparationReviewService, SimpleNamespace()),
        security_runtime=cast(ConsultationSecurityRuntime, SimpleNamespace(context_resolver=None)),
    )
    paths = {r.path for r in router.routes}
    assert "/api/v1/preparation/{package_id}/working-buyer-responses" in paths
    assert "/api/v1/preparation/{package_id}/working-buyer-responses/review-notes" in paths

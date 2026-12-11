from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

import pytest
from app.modules.membership.application.buyer_price_preview import (
    BuyerPriceSelection,
    build_buyer_price_preview,
)
from app.modules.membership.application.financial_report import (
    FinancialReportLineProjection,
    FinancialReportProjection,
)


def test_native_sized_price_selection_is_bounded_to_two_hundred_lines():
    lines = tuple(
        FinancialReportLineProjection(uuid4(), "SALES", "Private label", "1", "u", 100, "EUR")
        for _ in range(201)
    )
    report = FinancialReportProjection(
        uuid4(), uuid4(), "EUR", datetime.now(UTC), 1, {}, lines, "PUBLISHED", 1
    )
    items = [
        BuyerPriceSelection(line.line_id, "6", f"Line {n}", True, 100)
        for n, line in enumerate(lines)
    ]
    assert (
        len(cast(list[dict[str, Any]], build_buyer_price_preview(report, 1, items[:200])["lines"]))
        == 200
    )
    with pytest.raises(ValueError, match="INVALID_SELECTION"):
        build_buyer_price_preview(report, 1, items)


def test_native_subtotal_is_bound_to_an_explicit_group_without_duplicate_or_foreign_lines():
    from io import BytesIO

    from app.modules.membership.application.native_buyer_price import (
        GenerateNativeBuyerPriceCommand,
        NativePriceBinding,
    )
    from app.modules.membership.infrastructure.native_buyer_price import _project
    from app.modules.membership.infrastructure.native_price_xlsx import inspect_native_price
    from openpyxl import load_workbook

    from tests.application.test_native_price_xlsx import template

    line1, line2 = uuid4(), uuid4()
    report = FinancialReportProjection(
        uuid4(),
        uuid4(),
        "EUR",
        datetime.now(UTC),
        1,
        {},
        (
            FinancialReportLineProjection(line1, "SALES", "private1", "1", "u", 100, "EUR"),
            FinancialReportLineProjection(line2, "SALES", "private2", "1", "u", 200, "EUR"),
        ),
        "PUBLISHED",
        1,
    )
    raw = template()
    region = next(r for r in inspect_native_price(raw)["regions"] if r["locator"] == "Prix!H4")
    binding = dict(
        locator=region["locator"],
        expected_xml_sha256=region["expected_xml_sha256"],
        source_line_id=None,
        source_line_ids=[line1],
        value_kind="SELECTED_TOTAL_HT",
    )
    command = GenerateNativeBuyerPriceCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        case_id=report.case_id,
        document_id=uuid4(),
        expected_version=0,
        expected_case_revision=1,
        report_id=report.report_id,
        expected_report_revision=1,
        template=dict(document_id=uuid4(), dce_version_id=uuid4(), sha256="a" * 64),
        items=[
            dict(
                source_line_id=line1,
                lot_reference="6",
                buyer_label="line1",
                amount_is_ht=True,
                unit_price_ht_minor=100,
            ),
            dict(
                source_line_id=line2,
                lot_reference="6",
                buyer_label="line2",
                amount_is_ht=True,
                unit_price_ht_minor=200,
            ),
        ],
        bindings=[binding],
    )
    _source, result, _review, missing = _project(report, command, raw)
    assert not missing and load_workbook(BytesIO(result["content"])).active["H4"].value == 1
    with pytest.raises(ValueError):
        NativePriceBinding(**{**binding, "source_line_ids": [line1, line1]})
    with pytest.raises(ValueError):
        GenerateNativeBuyerPriceCommand(
            **{**command.model_dump(), "bindings": [{**binding, "source_line_ids": [uuid4()]}]}
        )

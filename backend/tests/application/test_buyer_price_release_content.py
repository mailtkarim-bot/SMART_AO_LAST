import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.modules.membership.application.buyer_price_preview import (
    BuyerPriceSelection,
    build_buyer_price_release_content,
)
from app.modules.membership.application.financial_report import (
    FinancialReportLineProjection,
    FinancialReportProjection,
)


@pytest.fixture
def source():
    line = FinancialReportLineProjection(uuid4(), "SALES", "Private label", "2", "u", 200, "EUR")
    return FinancialReportProjection(
        uuid4(),
        uuid4(),
        "EUR",
        datetime.now(UTC),
        1,
        {"gross_margin_minor": 50},
        (line,),
        "PUBLISHED",
        2,
    )


def test_commercial_bytes_are_exact_and_omit_private_source_fields(source):
    items = [BuyerPriceSelection(source.lines[0].line_id, "1", "Prestation", True, 100)]
    content = build_buyer_price_release_content(source, 2, items)
    assert content == build_buyer_price_release_content(source, 2, items)
    assert json.loads(content) == {
        "schema_version": 1,
        "currency_code": "EUR",
        "lines": [
            {
                "lot_reference": "1",
                "buyer_label": "Prestation",
                "quantity_decimal": "2",
                "unit": "u",
                "total_ht_minor": 200,
                "unit_price_ht_minor": 100,
            }
        ],
    }


@pytest.mark.parametrize("ht,unit_price", [(False, 100), (True, None), (True, 99)])
def test_missing_or_unreconciled_price_refuses_commercial_bytes(source, ht, unit_price):
    items = [BuyerPriceSelection(source.lines[0].line_id, "1", "Prestation", ht, unit_price)]
    with pytest.raises(ValueError, match="BUYER_PRICE_INCOMPLETE"):
        build_buyer_price_release_content(source, 2, items)

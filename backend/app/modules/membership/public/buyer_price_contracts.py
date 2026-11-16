"""Closed private preview contract, separate from any buyer publication."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.membership.application.buyer_price_preview import BuyerPriceSelection


class BuyerPriceItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_line_id: UUID
    lot_reference: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
    ]
    buyer_label: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
    ]
    amount_is_ht: bool = Field(default=False, strict=True)
    unit_price_ht_minor: int | None = Field(
        default=None, ge=0, le=9_007_199_254_740_991, strict=True
    )

    def selection(self) -> BuyerPriceSelection:
        return BuyerPriceSelection(**self.model_dump())


class BuyerPricePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=0, strict=True)
    items: list[BuyerPriceItemRequest] = Field(min_length=1, max_length=50)


class BuyerPriceLineResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_line_id: UUID
    lot_reference: str
    buyer_label: str
    quantity_decimal: str
    unit: str
    amount_minor: int
    amount_basis: Literal["HT", "UNKNOWN"]
    unit_price_ht_minor: int | None
    missing: list[
        Literal[
            "AMOUNT_HT_UNKNOWN",
            "UNIT_PRICE_UNKNOWN",
            "QUANTITY_UNKNOWN",
            "UNIT_UNKNOWN",
            "TOTAL_RECONCILIATION_REQUIRED",
        ]
    ]


class BuyerPricePreviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1]
    case_id: UUID
    report_id: UUID
    report_revision: int
    currency_code: str
    state: Literal["PRIVATE_PREVIEW"]
    coverage: Literal["UNKNOWN"]
    gate_effect: Literal["NONE"]
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    lines: list[BuyerPriceLineResponse]

"""Closed intents for private price working versions, without a release authority."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.membership.application.buyer_price_preview import BuyerPriceSelection
from app.platform.events.command_contracts import ApplicationCommand


class BuyerPriceItemInput(BaseModel):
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


class SaveBuyerPriceDraftCommand(ApplicationCommand):
    command_type = "SaveBuyerPriceDraft"
    case_id: UUID
    report_id: UUID
    document_id: UUID
    expected_revision: int = Field(ge=0, strict=True)
    expected_document_version: int = Field(ge=0, le=2_147_483_646, strict=True)
    expected_preview_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    items: list[BuyerPriceItemInput] = Field(min_length=1, max_length=50)

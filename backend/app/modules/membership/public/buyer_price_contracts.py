"""Closed private preview contract, separate from any buyer publication."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.membership.application.buyer_price_draft_commands import BuyerPriceItemInput


class BuyerPriceItemRequest(BuyerPriceItemInput):
    pass


class BuyerPricePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=0, strict=True)
    items: list[BuyerPriceItemRequest] = Field(min_length=1, max_length=200)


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


class SaveBuyerPriceDraftRequest(BuyerPricePreviewRequest):
    command_id: UUID
    idempotency_key: UUID
    correlation_id: UUID | None = None
    document_id: UUID
    expected_document_version: int = Field(ge=0, le=2_147_483_646, strict=True)
    expected_preview_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class BuyerPriceDraftReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command_id: UUID
    idempotency_key: UUID
    result_code: Literal["BUYER_PRICE_DRAFT_SAVED"]
    aggregate_refs: list[dict]
    event_ids: list[UUID]
    replayed: bool


class BuyerPriceDraftReferenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: UUID
    version: int
    report_id: UUID
    report_revision: int
    content_sha256: str
    created_at: datetime


class BuyerPriceDraftCatalogResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: UUID
    coverage: Literal["PARTIAL"] = "PARTIAL"
    items: list[BuyerPriceDraftReferenceResponse]


class BuyerPriceDraftVersionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: Literal["PRIVATE_DRAFT"] = "PRIVATE_DRAFT"
    reference: BuyerPriceDraftReferenceResponse
    case_revision: int | None = None
    source_state: Literal["EXACT_PUBLISHED", "UNKNOWN"]
    preview: BuyerPricePreviewResponse | None


class ReleaseBuyerPriceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    command_id: UUID
    idempotency_key: UUID
    correlation_id: UUID | None = None
    expected_case_revision: int = Field(ge=0, strict=True)
    expected_private_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    expected_commercial_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    human_confirmed: bool = Field(strict=True)
    justification: str = Field(min_length=1, max_length=2000)


class BuyerPriceReleaseReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    command_id: UUID
    idempotency_key: UUID
    result_code: Literal["BUYER_PRICE_RELEASE_RECORDED"]
    aggregate_refs: list[dict]
    event_ids: list[UUID]
    replayed: bool


class BuyerPriceReleaseActReference(BaseModel):
    model_config = ConfigDict(extra="forbid")
    release_id: UUID
    private_sha256: str
    commercial_sha256: str
    justification: str
    created_at: datetime
    dce_version_id: UUID | None
    case_scope_fingerprint: str


class BuyerPriceReleaseActsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: UUID
    document_id: UUID
    version: int
    items: list[BuyerPriceReleaseActReference]

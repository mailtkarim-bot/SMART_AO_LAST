"""Closed native-price intents; a generated workbook grants no release authority."""

from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.membership.application.buyer_price_draft_commands import BuyerPriceItemInput
from app.modules.preparation.public.contracts import BuyerDocxTemplateReference
from app.platform.events.command_contracts import ApplicationCommand
from app.platform.security.context import ActorContext


class NativePriceBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    locator: str = Field(min_length=1, max_length=160)
    expected_xml_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_line_id: UUID | None = None
    source_line_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=200)
    value_kind: Literal["QUANTITY", "UNIT_PRICE_HT", "TOTAL_HT", "SELECTED_TOTAL_HT"]

    @model_validator(mode="after")
    def source_required(self):
        if (self.value_kind == "SELECTED_TOTAL_HT") != (self.source_line_id is None):
            raise ValueError("NATIVE_PRICE_SOURCE_REQUIRED")
        if self.source_line_ids is not None and (
            self.value_kind != "SELECTED_TOTAL_HT"
            or len(set(self.source_line_ids)) != len(self.source_line_ids)
        ):
            raise ValueError("NATIVE_PRICE_DUPLICATE_SUBTOTAL_SOURCE")
        return self


class NativePriceGenerationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    document_id: UUID
    expected_case_revision: int = Field(ge=0, strict=True)
    expected_version: int = Field(ge=0, le=2147483646, strict=True)
    report_id: UUID
    expected_report_revision: int = Field(ge=0, strict=True)
    template: BuyerDocxTemplateReference
    items: list[BuyerPriceItemInput] = Field(min_length=1, max_length=200)
    bindings: list[NativePriceBinding] = Field(min_length=1, max_length=601)

    @model_validator(mode="after")
    def unique(self):
        if len({i.source_line_id for i in self.items}) != len(self.items) or len(
            {i.locator for i in self.bindings}
        ) != len(self.bindings):
            raise ValueError("NATIVE_PRICE_DUPLICATE_BINDING")
        ids = {i.source_line_id for i in self.items}
        if any(
            b.source_line_id is not None
            and b.source_line_id not in ids
            or any(i not in ids for i in (b.source_line_ids or []))
            for b in self.bindings
        ):
            raise ValueError("NATIVE_PRICE_SOURCE_LINE_UNKNOWN")
        return self


class GenerateNativeBuyerPriceCommand(NativePriceGenerationInput, ApplicationCommand):
    command_type = "GenerateNativeBuyerPrice"
    case_id: UUID


class ReleaseNativeBuyerPriceCommand(ApplicationCommand):
    command_type = "ReleaseNativeBuyerPrice"
    case_id: UUID
    artifact_id: UUID
    expected_case_revision: int = Field(ge=0, strict=True)
    expected_private_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_commercial_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    human_confirmed: bool = Field(strict=True)
    justification: str = Field(min_length=1, max_length=2000)

    @field_validator("human_confirmed")
    @classmethod
    def confirm(cls, value):
        if not value:
            raise ValueError("HUMAN_CONFIRMATION_REQUIRED")
        return value


class NativeBuyerPriceReader(Protocol):
    def templates(self, *, actor: ActorContext, case_id: UUID) -> dict: ...
    def inspect(self, *, actor: ActorContext, case_id: UUID, document_id: UUID) -> dict: ...
    def list_versions(self, *, actor: ActorContext, case_id: UUID) -> dict: ...
    def get(self, *, actor: ActorContext, case_id: UUID, artifact_id: UUID) -> dict: ...
    def file(
        self, *, actor: ActorContext, case_id: UUID, artifact_id: UUID
    ) -> tuple[bytes, str]: ...

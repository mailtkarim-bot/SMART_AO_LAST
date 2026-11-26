"""Exact commands for non-releaseable buyer wording."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.preparation.application.review_commands import _reject_financial_text
from app.modules.preparation.public.contracts import BuyerDocxTemplateReference
from app.platform.events.command_contracts import ApplicationCommand


class WorkingXlsxField(BaseModel):
    model_config = ConfigDict(extra="forbid")
    locator: str = Field(min_length=1, max_length=160)
    expected_xml_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    content: str = Field(max_length=6000)
    missing: str = Field(min_length=1, max_length=2000)
    source_note: str = Field(min_length=1, max_length=1000)
    source_document_id: UUID | None = None
    source_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @field_validator("missing", "source_note")
    @classmethod
    def visible_text(cls, value):
        if not value.strip():
            raise ValueError("WORKING_BUYER_MISSING_NOTE_REQUIRED")
        return value

    _safe = field_validator("content", "missing", "source_note", mode="before")(
        _reject_financial_text
    )


class CreateWorkingBuyerXlsxCommand(ApplicationCommand):
    command_type = "CreateWorkingBuyerXlsx"
    package_id: UUID
    expected_package_revision: int = Field(ge=0)
    draft_id: UUID
    expected_source_context_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    template: BuyerDocxTemplateReference
    fields: list[WorkingXlsxField] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def distinct_regions(self):
        if len({x.locator for x in self.fields}) != len(self.fields):
            raise ValueError("WORKING_BUYER_DUPLICATE_REGION")
        return self


class RequestWorkingBuyerReviewCommand(ApplicationCommand):
    command_type = "RequestWorkingBuyerReview"
    package_id: UUID
    expected_package_revision: int = Field(ge=0)
    draft_id: UUID
    version: int = Field(gt=0)
    expected_revision: int = Field(gt=0)
    expected_content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class RecordWorkingBuyerReviewCommand(RequestWorkingBuyerReviewCommand):
    command_type = "RecordWorkingBuyerReview"
    review_note: str = Field(min_length=1, max_length=2000)
    _safe = field_validator("review_note", mode="before")(_reject_financial_text)

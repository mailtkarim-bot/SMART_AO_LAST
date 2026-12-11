from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from app.platform.events.command_contracts import ApplicationCommand


class PreparationResponsePlanItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement_id: UUID
    section_code: Literal[
        "COVER", "UNDERSTANDING", "METHOD", "RESOURCES", "SCHEDULE", "RISKS", "SOURCES"
    ]
    source_proposal_id: UUID | None = None
    source_kind: Literal["ENTERPRISE_PROPOSAL", "DCE_REQUIREMENT"] = "ENTERPRISE_PROPOSAL"

    @model_validator(mode="after")
    def source_nature(self):
        if self.source_kind == "DCE_REQUIREMENT" and self.source_proposal_id is not None:
            raise ValueError("DCE_SOURCE_CANNOT_ASSERT_ENTERPRISE_PROPOSAL")
        return self

    @model_serializer(mode="wrap")
    def legacy_source_payload(self, handler: SerializerFunctionWrapHandler):
        result = handler(self)
        if self.source_kind == "ENTERPRISE_PROPOSAL":
            result.pop("source_kind", None)
        return result


class CreatePreparationResponsePlanCommand(ApplicationCommand):
    """Create one immutable response-plan version for an exact preparation package."""

    command_type = "CreatePreparationResponsePlan"

    plan_id: UUID
    package_id: UUID
    expected_package_revision: int = Field(ge=0)
    items: list[PreparationResponsePlanItem] = Field(min_length=1, max_length=64)
    source_model_version: Literal[1, 2] | None = None

    @model_serializer(mode="wrap")
    def legacy_plan_payload(self, handler):
        result = handler(self)
        if self.source_model_version is None:
            result.pop("source_model_version", None)
        return result

    @model_validator(mode="after")
    def source_model(self):
        if self.source_model_version == 1 and any(
            i.source_kind == "DCE_REQUIREMENT" for i in self.items
        ):
            raise ValueError("DCE_SOURCE_REQUIRES_MODEL_2")
        return self

    @field_validator("items")
    @classmethod
    def unique_requirement_sections(
        cls, items: list[PreparationResponsePlanItem]
    ) -> list[PreparationResponsePlanItem]:
        identities = [(item.requirement_id, item.section_code) for item in items]
        if len(identities) != len(set(identities)):
            raise ValueError("RESPONSE_PLAN_ITEM_DUPLICATE")
        kinds: dict[UUID, str] = {}
        for item in items:
            if item.requirement_id in kinds and kinds[item.requirement_id] != item.source_kind:
                raise ValueError("RESPONSE_PLAN_SOURCE_KIND_CONFLICT")
            kinds[item.requirement_id] = item.source_kind
        return items

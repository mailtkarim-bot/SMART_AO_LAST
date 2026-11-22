"""Application ports for preparation read models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from sqlalchemy.orm import Session


@dataclass(frozen=True, slots=True)
class PreparationRequirementInput:
    """Minimal DCE requirement facts used by deterministic readiness and generation."""

    requirement_id: UUID
    requirement_type: str
    directive_signal: str
    confirmation_outcome: str | None
    confirmation_id: UUID | None = None
    confirmation_revision: int | None = None


@dataclass(frozen=True, slots=True)
class PreparationDceInput:
    """Minimal DCE projection exposed to preparation application logic."""

    analysis_readiness: str
    requirements: tuple[PreparationRequirementInput, ...]
    source_manifest_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class PreparationDceReference:
    id: UUID
    lifecycle: str
    integrity: str
    corpus_hash: str | None


class PreparationDceReferenceReader(Protocol):
    def read_reference(
        self, *, session: Session, tenant_id: UUID, dce_version_id: UUID
    ) -> PreparationDceReference | None: ...


class PreparationDceReader(Protocol):
    """Read-only DCE projection port owned by the preparation application."""

    def read(
        self,
        *,
        session: Session,
        tenant_id: UUID,
        dce_version_id: UUID,
        as_of: datetime,
    ) -> PreparationDceInput | None: ...


PreparationRequirementState = Literal["CONFIRMED", "REVIEW_REQUIRED", "NOT_APPLICABLE", "UNKNOWN"]
PreparationSourceState = Literal["CURRENT", "EXPIRED", "UNKNOWN"]


@dataclass(frozen=True, slots=True)
class PreparationResponsePlanFact:
    proposal_id: UUID
    requirement_id: UUID | None
    task_id: UUID | None
    capability_version_id: UUID
    validity_state: PreparationSourceState
    evidence_state: PreparationSourceState
    proof_refs: tuple[tuple[UUID, str], ...]


@dataclass(frozen=True, slots=True)
class PreparationResponsePlanSources:
    dce_current: bool
    requirement_states: dict[UUID, PreparationRequirementState]
    facts: dict[UUID, PreparationResponsePlanFact]
    buyer_sources: dict[UUID, dict] = field(default_factory=dict)


class PreparationResponsePlanSourceReader(Protocol):
    """Resolve exact Case/DCE requirements and existing reusable capability proofs."""

    def read(
        self,
        *,
        session: Session,
        tenant_id: UUID,
        case_id: UUID,
        assignment_id: UUID,
        dce_version_id: UUID,
        requirement_ids: set[UUID],
        proposal_ids: set[UUID],
        evaluated_at: datetime,
        source_kinds: dict[UUID, str] | None = None,
    ) -> PreparationResponsePlanSources: ...


class PreparationPrivateSourceDigestReader(Protocol):
    """Read authorized proof digests or bounded bytes; storage keys stay internal."""

    def read_digest(self, *, storage_key: str, max_bytes: int) -> tuple[int, str]: ...

    def read_verified_bytes(self, *, storage_key: str, max_bytes: int) -> bytes: ...

"""Deterministic technical-document content assembly."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.modules.preparation.application.ports import PreparationRequirementInput
from app.modules.preparation.public.contracts import ResponseContribution


def build_response_coverage(*, requirements, contributions, regions=None) -> list[dict[str, Any]]:
    """Confront all safe DCE signals with one verified artifact, never infer compliance."""
    rows = []
    for point in requirements:
        if point.document_family in {"DPGF", "BPU"}:
            continue
        current = (
            point.source_proof_state == "CURRENT_SOURCE"
            and point.confirmation_outcome == "CONFIRMED"
        )
        pieces = []
        for (requirement, section), part in contributions.items():
            if requirement != str(point.requirement_id):
                continue
            targets = (
                [None]
                if regions is None
                else [
                    region
                    for region in regions
                    if region.get("source")
                    and region["source"]["requirement_id"] == requirement
                    and region["source"]["section_code"] == section
                ]
            )
            for region in targets:
                pieces.append(
                    dict(
                        section_code=section,
                        locator=region["locator"]
                        if region
                        else f"bytes:{part.start_byte}-{part.end_byte}",
                        start_byte=None if region else part.start_byte,
                        end_byte=None if region else part.end_byte,
                        sha256=region["text_sha256"] if region else part.raw_sha256,
                        text_present=bool(part.text)
                        and (region is None or region["state"] == "FILLED"),
                        missing=part.missing,
                    )
                )
        has_text = any(piece["text_present"] for piece in pieces)
        has_gaps = any(
            not piece["text_present"]
            or (
                piece["missing"]
                and piece["missing"] != "UNKNOWN — absence de manque non démontrée."
            )
            for piece in pieces
        )
        candidate = point.structured_candidate
        rows.append(
            dict(
                requirement_id=point.requirement_id,
                document_family=point.document_family,
                source_state=point.source_proof_state,
                confirmation=point.confirmation_outcome,
                source_locator=point.source_locator_label,
                source_anchor=asdict(point.source_anchor) if point.source_anchor else None,
                lot_candidates=list(candidate.lot_numbers)
                if current and candidate is not None and candidate.lot_state == "CANDIDATE"
                else [],
                applicability="UNKNOWN",
                coverage="UNKNOWN",
                signature="UNKNOWN",
                response_state=(
                    "UNKNOWN"
                    if not current
                    else "MISSING"
                    if not has_text
                    else "TEXT_WITH_GAPS"
                    if has_gaps
                    else "TEXT_PRESENT"
                ),
                pieces=pieces,
            )
        )
    return rows


@dataclass(frozen=True, slots=True)
class ResponsePlanDraftItem:
    requirement_id: UUID
    section_code: str
    capability_name: str | None
    capability_title: str | None
    capability_version_number: int | None
    verified_source_count: int
    source_snapshot: str | None = None
    source_kind: str = "ENTERPRISE_PROPOSAL"
    buyer_source_state: str = "UNKNOWN"


_RESPONSE_PLAN_SECTIONS = {
    "COVER": "Présentation",
    "UNDERSTANDING": "Compréhension du besoin",
    "METHOD": "Méthodologie",
    "RESOURCES": "Moyens mobilisés",
    "SCHEDULE": "Planning",
    "RISKS": "Risques et prévention",
    "SOURCES": "Références",
}


def build_response_plan_draft(
    *,
    plan_version: int,
    draft_version: int,
    items: tuple[ResponsePlanDraftItem, ...],
    contributions: tuple[ResponseContribution, ...] | None = None,
) -> str:
    """Render a non-financial, versioned outline from resolved plan facts only."""
    sections = sorted({item.section_code for item in items})
    if not items or any(section not in _RESPONSE_PLAN_SECTIONS for section in sections):
        raise ValueError("invalid response-plan draft items")
    by_item: dict[tuple[UUID, str], ResponseContribution] = {}
    if contributions is not None:
        identities = [(value.requirement_id, value.section_code) for value in contributions]
        expected = {(item.requirement_id, item.section_code) for item in items}
        if len(identities) != len(set(identities)) or set(identities) != expected:
            raise ValueError("CONTRIBUTION_PLAN_MISMATCH")
        by_item = {(value.requirement_id, value.section_code): value for value in contributions}
    ordered = sorted(items, key=lambda item: (item.section_code, str(item.requirement_id)))
    lines = [
        "# Brouillon de réponse technique",
        "",
        f"Plan de réponse — révision {plan_version}",
        f"Brouillon — version {draft_version}",
        "",
        "> Trame non contractuelle. Le Collaborateur rédige et vérifie chaque contribution.",
        "",
    ]
    for section in sections:
        lines.extend([f"## {_RESPONSE_PLAN_SECTIONS[section]}", ""])
        section_items = [item for item in ordered if item.section_code == section]
        for index, item in enumerate(section_items, start=1):
            if item.source_kind == "DCE_REQUIREMENT":
                if item.buyer_source_state != "CURRENT" or item.source_snapshot is None:
                    raise ValueError("buyer source is not verified")
                origin = [
                    "- Consigne acheteur : source DCE exacte relue.",
                    (
                        "- Justificatifs de l’entreprise : UNKNOWN ; "
                        "aucune affirmation d’entreprise justifiée par ce choix."
                    ),
                ]
            else:
                if (
                    item.verified_source_count <= 0
                    or item.capability_name is None
                    or item.capability_title is None
                ):
                    raise ValueError("response-plan source is not verified")
                origin = [
                    (
                        f"- Proposition choisie : {_safe_response_fact(item.capability_name)} — "
                        f"{_safe_response_fact(item.capability_title)} "
                        f"(version {item.capability_version_number})."
                    ),
                    (
                        f"- {item.verified_source_count} pièce(s) relue(s); "
                        "SHA-256 recalculés et concordants avec le manifeste privé."
                    ),
                ]
            contribution = by_item.get((item.requirement_id, item.section_code))
            wording = "- Contribution : à rédiger et vérifier par le Collaborateur."
            if contribution is not None:
                snapshot = json.loads(item.source_snapshot) if item.source_snapshot else {}
                if not isinstance(snapshot, dict):
                    raise ValueError("CONTRIBUTION_SOURCE_UNKNOWN")
                buyer = snapshot.get("buyer", {})
                context_review = (
                    isinstance(buyer, dict)
                    and buyer.get("context_review_state") == "REVIEW_REQUIRED"
                )
                missing = _safe_response_fact(contribution.missing)
                if context_review:
                    missing = (
                        missing + " | " if missing else ""
                    ) + "Contexte source à relire : aucune obligation héritée."
                wording = (
                    "- Rédaction humaine — non validée par la seule saisie :\n"
                    + "\n".join(
                        "> " + _safe_response_fact(line)
                        for line in contribution.content.splitlines()
                    )
                    + ("\n> UNKNOWN — contenu non rédigé." if not contribution.content else "")
                    + "\n- Manques déclarés : "
                    + (missing or "UNKNOWN — absence de manque non démontrée.")
                    + "\n- Couverture de l’exigence : UNKNOWN — revue humaine exacte requise."
                )
            lines.extend(
                [
                    f"### Exigence {index}"
                    + (
                        f" — {item.requirement_id} / {item.section_code}"
                        if contribution is not None
                        else ""
                    ),
                    *origin,
                    *(
                        (["- Sources résolues côté serveur : " + item.source_snapshot])
                        if contribution is not None and item.source_snapshot
                        else []
                    ),
                    wording,
                    "",
                ]
            )
    return "\n".join(lines)


def _safe_response_fact(value: str) -> str:
    """Keep persisted labels on one escaped Markdown line."""
    return (
        " ".join(value.split())
        .replace("\\", "\\\\")
        .replace("`", "\\`")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


@dataclass(frozen=True, slots=True)
class TechnicalDocumentFacts:
    """Server-resolved facts allowed in a collaborator technical draft."""

    case_id: UUID
    dce_version_id: UUID
    readiness_state: str
    readiness_revision: int
    document_version: int
    requirements: tuple[PreparationRequirementInput, ...]
    blocker_codes: tuple[str, ...]
    warning_codes: tuple[str, ...]


def build_technical_document(facts: TechnicalDocumentFacts) -> str:
    """Build canonical Markdown without sources, secrets or financial facts."""

    lines = [
        "# Réponse technique — préparation contrôlée",
        "",
        "## Identification de la préparation",
        f"- Affaire : `{facts.case_id}`",
        f"- Version DCE : `{facts.dce_version_id}`",
        f"- État de complétude : `{facts.readiness_state}`",
        f"- Révision de complétude : `{facts.readiness_revision}`",
        f"- Version du document : `{facts.document_version}`",
        "",
        "## Exigences DCE confirmées",
    ]
    if facts.requirements:
        lines.extend(
            f"- `{item.requirement_id}` — {item.requirement_type} — "
            f"{item.directive_signal} — {item.confirmation_outcome or 'PENDING_HUMAN_CONFIRMATION'}"
            for item in facts.requirements
        )
    else:
        lines.append("- Aucune exigence matérialisée dans le périmètre courant.")
    lines.extend(
        [
            "",
            "## Contrôle de complétude",
            "- Blocages : " + (", ".join(facts.blocker_codes) or "aucun"),
            "- Avertissements : " + (", ".join(facts.warning_codes) or "aucun"),
            "",
            "Ce document est un brouillon technique versionné réservé au contrôle humain.",
        ]
    )
    return "\n".join(lines) + "\n"


class ControlledDocumentKind(StrEnum):
    DC1 = "DC1"
    DC2 = "DC2"
    DC4 = "DC4"


@dataclass(frozen=True, slots=True)
class EnterpriseDocumentFact:
    document_kind: str
    verification_status: str
    expires_at: date | None


@dataclass(frozen=True, slots=True)
class ControlledDocumentResult:
    kind: ControlledDocumentKind
    content: str
    blockers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ControlledDraftServerFacts:
    """Facts resolved by the server and safe to project into controlled drafts."""

    case_id: UUID
    dce_version_id: UUID
    readiness_state: str
    readiness_revision: int
    confirmed_requirement_ids: tuple[UUID, ...]
    blocker_codes: tuple[str, ...]
    warning_codes: tuple[str, ...]

    def for_kind(self, kind: ControlledDocumentKind) -> dict[str, str]:
        """Return a closed, kind-specific allowlist; never infer legal assertions."""
        common = {
            "case_id": str(self.case_id),
            "dce_version_id": str(self.dce_version_id),
            "readiness_state": self.readiness_state,
            "readiness_revision": str(self.readiness_revision),
            "blocker_codes": ", ".join(self.blocker_codes) or "NONE",
            "warning_codes": ", ".join(self.warning_codes) or "NONE",
        }
        if kind is ControlledDocumentKind.DC1:
            return {
                **common,
                "confirmed_requirement_count": str(len(self.confirmed_requirement_ids)),
            }
        if kind is ControlledDocumentKind.DC2:
            return {
                **common,
                "confirmed_requirement_ids": ", ".join(
                    sorted(str(requirement_id) for requirement_id in self.confirmed_requirement_ids)
                )
                or "NONE",
            }
        if kind is ControlledDocumentKind.DC4:
            return {
                **common,
                "scope_policy": "DCE_REQUIREMENTS_ONLY",
            }
        raise ValueError(f"unsupported controlled document kind: {kind}")


def cross_match_enterprise_documents(
    *,
    required_kinds: tuple[str, ...],
    documents: tuple[EnterpriseDocumentFact, ...],
    as_of: date,
) -> tuple[str, ...]:
    """Return only missing/expired blockers; never infer legal validity."""
    blockers: list[str] = []
    for kind in required_kinds:
        matching = [document for document in documents if document.document_kind == kind]
        if not any(
            document.verification_status == "VALIDATED"
            and (document.expires_at is None or document.expires_at >= as_of)
            for document in matching
        ):
            blockers.append(f"ENTERPRISE_DOCUMENT_{kind}_NOT_VALIDATED")
    return tuple(blockers)


def build_controlled_btp_document(
    *,
    kind: ControlledDocumentKind,
    case_id: UUID,
    dce_version_id: UUID,
    document_version: int,
    facts: dict[str, str],
    blockers: tuple[str, ...],
) -> ControlledDocumentResult:
    """Build a non-binding Markdown envelope from server-provided facts only."""
    ordered_facts = sorted(facts.items())
    lines = [
        f"# {kind.value} — brouillon contrôlé",
        "",
        "> Document de préparation non contractuel. Validation humaine et "
        "signature externe obligatoires.",
        "",
        "## Traçabilité",
        f"- Affaire : `{case_id}`",
        f"- Version DCE : `{dce_version_id}`",
        f"- Version du document : `{document_version}`",
        "",
        "## Faits fournis par le serveur",
    ]
    lines.extend(f"- {key} : {value or '[À COMPLÉTER]'}" for key, value in ordered_facts)
    lines.extend(
        [
            "",
            "## Contrôles à effectuer",
            "- Blocages : " + (", ".join(blockers) or "aucun détecté"),
            "- Les champs absents, les échéances et la conformité juridique restent "
            "à confirmer par un opérateur habilité.",
        ]
    )
    return ControlledDocumentResult(kind=kind, content="\n".join(lines) + "\n", blockers=blockers)

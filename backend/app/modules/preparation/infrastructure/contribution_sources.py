"""Closed DCE provenance snapshot for a human response contribution."""

import hashlib
import json
from dataclasses import asdict
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import sqlalchemy as sa

from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.dce.infrastructure.case_dce_reading_reader import SqlAlchemyCaseDceReadingReader
from app.modules.dce.infrastructure.models.dce_extraction import DceDocumentExtractionFragmentRecord
from app.modules.dce.infrastructure.models.dce_requirements import DceRequirementRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.membership.public.text_safety import contains_forbidden_text
from app.platform.events.dispatcher import CommandExecutionError


def current_scope_qualifications(session, *, tenant_id, case_id, dce_version_id):
    from app.modules.case.infrastructure.analysis_summary_reader import (
        SqlAlchemyCaseAnalysisSummaryReader,
    )

    summary = SqlAlchemyCaseAnalysisSummaryReader(session).get(
        tenant_id=tenant_id, case_id=case_id, include_follow_ups=False
    )
    if (
        not summary
        or UUID(str(summary["dce_version_id"])) != dce_version_id
        or summary["source_context_state"] != "CURRENT"
    ):
        return {}
    result = {}
    for axis in summary["axes"]:
        for point in axis["items"]:
            act = point.get("human_assessment")
            treatment = act.get("treatment") if act and act["state"] == "CURRENT" else None
            value = treatment.get("applicability") if treatment else None
            if point["kind"] == "REQUIREMENT" and value in {"APPLIES", "NOT_APPLICABLE"}:
                result[UUID(str(point["item_id"]))] = {
                    "value": value,
                    "reference": {
                        "assessment_id": str(act["assessment_id"]),
                        "revision": act["revision"],
                        "source_context_sha256": act["source_context_sha256"],
                    },
                }
    return result


def contribution_source_snapshots(
    session, *, tenant_id, case_id, dce_version_id, contributions, source_kinds=None
):
    for model, condition, identity in [
        (CaseRecord, CaseRecord.id == case_id, CaseRecord.id),
        (
            DceRequirementRecord,
            DceRequirementRecord.id.in_([item.requirement_id for item in contributions]),
            DceRequirementRecord.id,
        ),
        (
            DceDocumentRecord,
            DceDocumentRecord.dce_version_id == dce_version_id,
            DceDocumentRecord.id,
        ),
        (DceVersionRecord, DceVersionRecord.id == dce_version_id, DceVersionRecord.id),
    ]:
        session.scalars(
            sa.select(model)
            .where(model.tenant_id == tenant_id, condition)
            .order_by(identity)
            .execution_options(populate_existing=True)
            .with_for_update(nowait=True)
        ).all()
    lookup = SqlAlchemyCaseDceReadingReader(session).get(tenant_id=tenant_id, case_id=case_id)
    if (
        lookup is None
        or lookup.reading is None
        or lookup.reading.dce_version_id != dce_version_id
        or lookup.dce_freshness != "CURRENT"
        or lookup.case_lifecycle != "ACTIVE"
        or lookup.reading.lifecycle != "ADMITTED"
        or lookup.reading.integrity != "VERIFIED"
    ):
        raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN")
    scope_fingerprint = session.scalar(
        sa.select(CaseRecord.scope_fingerprint).where(
            CaseRecord.tenant_id == tenant_id, CaseRecord.id == case_id
        )
    )
    requirements = {point.requirement_id: point for point in lookup.reading.requirements}
    scopes = (
        current_scope_qualifications(
            session, tenant_id=tenant_id, case_id=case_id, dce_version_id=dce_version_id
        )
        if source_kinds is not None
        else {}
    )
    result = {}
    for contribution in contributions:
        point = requirements.get(contribution.requirement_id)
        source: dict[str, Any] = {
            "dce_version_id": str(dce_version_id),
            "requirement_id": str(contribution.requirement_id),
            "source_state": "UNKNOWN",
            "lot": "UNKNOWN",
            "case_scope_fingerprint": scope_fingerprint,
        }
        if source_kinds is not None:
            source.update(
                schema_version=2,
                applicability=scopes.get(contribution.requirement_id, {}).get("value", "UNKNOWN"),
                scope_qualification=scopes.get(contribution.requirement_id, {}).get("reference"),
            )
        if (
            source_kinds is not None
            and point is not None
            and getattr(point, "uncertainty_status", None) == "CONTEXT_REVIEW_REQUIRED"
        ):
            source["context_review_state"] = "REVIEW_REQUIRED"
        if point is not None and point.document_family not in {"DPGF", "BPU"}:
            source.update(
                confirmation_revision=point.confirmation_revision,
                document_family=point.document_family,
                locator=point.source_locator_label,
            )
            anchor = point.source_anchor
            if (
                point.source_proof_state == "CURRENT_SOURCE"
                and anchor is not None
                and point.confirmation_outcome == "CONFIRMED"
                and point.confirmation_revision is not None
            ):
                source.update(
                    anchor=asdict(anchor),
                    source_state="CURRENT_SOURCE",
                    start_byte_offset=point.source_start_byte_offset,
                    end_byte_offset=point.source_end_byte_offset,
                )
                fragment = session.scalar(
                    sa.select(DceDocumentExtractionFragmentRecord).where(
                        DceDocumentExtractionFragmentRecord.tenant_id == tenant_id,
                        DceDocumentExtractionFragmentRecord.id == anchor.source_anchor_id,
                    )
                )
                start, end = point.source_start_byte_offset, point.source_end_byte_offset
                if (
                    fragment is not None
                    and start is not None
                    and end is not None
                    and hashlib.sha256(fragment.text.encode()).hexdigest() == anchor.fragment_sha256
                ):
                    try:
                        quote = fragment.text.encode()[start:end].decode("utf-8")
                    except UnicodeDecodeError:
                        quote = ""
                    if quote and (
                        source_kinds is not None
                        and source_kinds.get(contribution.requirement_id) == "DCE_REQUIREMENT"
                        or not contains_forbidden_text(quote)
                    ):
                        source["buyer_excerpt"] = quote
        if contribution.content and (
            source["source_state"] != "CURRENT_SOURCE" or not source.get("buyer_excerpt")
        ):
            raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN")
        result[contribution.requirement_id] = source
    return result


CONTRIBUTION_SOURCE_PREFIX = "- Sources résolues côté serveur : "


def source_kinds_for_artifact(
    session, *, tenant_id, case_id, dce_version_id, stored, package_id=None
):
    """A source marker is not authority: bind it to the scoped immutable plan."""
    from app.modules.preparation.infrastructure.models import (
        PreparationPackageRecord,
        PreparationResponsePlanRecord,
    )

    if not any(item.get("buyer", {}).get("schema_version") == 2 for item in stored):
        return None
    if not all(item.get("buyer", {}).get("schema_version") == 2 for item in stored):
        raise ValueError("mixed source contracts")
    refs = {(item["response_plan_id"], item["response_plan_version"]) for item in stored}
    if len(refs) != 1:
        raise ValueError("mixed response plans")
    plan_id, version = next(iter(refs))
    plan = session.scalar(
        sa.select(PreparationResponsePlanRecord)
        .join(
            PreparationPackageRecord,
            sa.and_(
                PreparationPackageRecord.tenant_id == tenant_id,
                PreparationPackageRecord.id == PreparationResponsePlanRecord.package_id,
            ),
        )
        .where(
            PreparationResponsePlanRecord.tenant_id == tenant_id,
            PreparationResponsePlanRecord.plan_id == UUID(plan_id),
            PreparationResponsePlanRecord.version == version,
            PreparationResponsePlanRecord.dce_version_id == dce_version_id,
            PreparationPackageRecord.case_id == case_id,
            *([PreparationPackageRecord.id == package_id] if package_id is not None else []),
        )
    )
    if plan is None or plan.content_json.get("schema_version") != 2:
        raise ValueError("source contract not found")
    expected = {(i["requirement_id"], i["section_code"]) for i in plan.content_json["items"]}
    actual = [(i["buyer"]["requirement_id"], i["section_code"]) for i in stored]
    if set(actual) != expected or len(actual) != len(expected):
        raise ValueError("source contract items differ")
    return {UUID(i["requirement_id"]): i["source_kind"] for i in plan.content_json["items"]}


def response_text_contains_private_data(
    session, *, tenant_id, case_id, dce_version_id, content, expected_plan=None
):
    """Exempt only a verified schema2 DCE quote value, never a prefixed line or free text."""
    if not contains_forbidden_text(content):
        return False
    lines = content.splitlines(keepends=True)
    try:
        rows = [
            json.loads(line[len(CONTRIBUTION_SOURCE_PREFIX) :])
            for line in lines
            if line.startswith(CONTRIBUTION_SOURCE_PREFIX)
        ]
        if expected_plan is not None and any(
            (r.get("response_plan_id"), r.get("response_plan_version")) != expected_plan[:2]
            for r in rows
        ):
            raise ValueError("artifact source plan differs")
        kinds = source_kinds_for_artifact(
            session,
            tenant_id=tenant_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            stored=rows,
            package_id=UUID(expected_plan[2])
            if expected_plan and len(expected_plan) == 3
            else None,
        )
        if kinds is None:
            return True
        validate_contribution_sources(
            session,
            tenant_id=tenant_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            content=content,
            package_id=UUID(expected_plan[2])
            if expected_plan and len(expected_plan) == 3
            else None,
        )
        filtered = []
        for line in lines:
            if line.startswith(CONTRIBUTION_SOURCE_PREFIX):
                item = json.loads(line[len(CONTRIBUTION_SOURCE_PREFIX) :])
                if kinds[UUID(item["buyer"]["requirement_id"])] == "DCE_REQUIREMENT":
                    item["buyer"]["buyer_excerpt"] = "CITATION_DCE_VERIFIEE"
                line = (
                    CONTRIBUTION_SOURCE_PREFIX
                    + json.dumps(item, ensure_ascii=False, sort_keys=True)
                    + "\n"
                )
            filtered.append(line)
        return contains_forbidden_text("".join(filtered))
    except (KeyError, TypeError, ValueError) as error:
        raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN") from error


def validate_contribution_sources(
    session, *, tenant_id, case_id, dce_version_id, content, package_id=None
):
    rows = [
        line[len(CONTRIBUTION_SOURCE_PREFIX) :]
        for line in content.splitlines()
        if line.startswith(CONTRIBUTION_SOURCE_PREFIX)
    ]
    if not rows:
        return
    try:
        if len(rows) > 64:
            raise ValueError("contribution budget")
        stored = [json.loads(line) for line in rows]
        contributions = [
            SimpleNamespace(
                requirement_id=UUID(item["buyer"]["requirement_id"]),
                content=(
                    ""
                    if item.get("buyer", {}).get("schema_version") == 2
                    and item.get("human_content_present") is False
                    else "present"
                ),
            )
            for item in stored
        ]
        identities = [(item["buyer"]["requirement_id"], item["section_code"]) for item in stored]
        if len(identities) != len(set(identities)):
            raise ValueError("duplicate contribution")
        kinds = source_kinds_for_artifact(
            session,
            tenant_id=tenant_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            stored=stored,
            package_id=package_id,
        )
        current = contribution_source_snapshots(
            session,
            tenant_id=tenant_id,
            case_id=case_id,
            dce_version_id=dce_version_id,
            contributions=contributions,
            source_kinds=kinds,
        )
        for item, contribution in zip(stored, contributions, strict=True):
            if (
                json.loads(json.dumps(current[contribution.requirement_id], default=str))
                != item["buyer"]
            ):
                raise ValueError("stale contribution source")
    except (KeyError, TypeError, ValueError) as error:
        raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN") from error

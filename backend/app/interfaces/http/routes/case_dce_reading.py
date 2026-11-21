"""SEC-01 guarded HTTP transport for closed Case-scoped DCE reading."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Response, status

from app.interfaces.http.dependencies.auth import resolve_bearer_context as _resolve_context
from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
from app.modules.dce.application.queries import CaseDceReadingAvailability
from app.modules.dce.application.source_anchor_projection import DceSourceAnchorProjection
from app.modules.dce.public.contracts import (
    CaseDceCoverageResponse,
    CaseDceReadingCountersResponse,
    CaseDceReadingDceResponse,
    CaseDceReadingRequirementResponse,
    CaseDceReadingResponse,
    CaseDceRequirementSourceResponse,
    CaseDceSourceAnchorResponse,
    CaseDceSourceLocatorResponse,
    CaseDceStructuredCandidateResponse,
)
from app.platform.security.authorization import AuthorizationRequest, AuthorizationResource
from app.platform.security.capabilities import Capability
from app.platform.security.context import DataClassification


def _source_anchor_response(
    anchor: DceSourceAnchorProjection | None,
) -> CaseDceSourceAnchorResponse | None:
    if anchor is None:
        return None
    locator = anchor.locator
    return CaseDceSourceAnchorResponse(
        source_anchor_id=anchor.source_anchor_id,
        dce_version_id=anchor.dce_version_id,
        dce_document_id=anchor.dce_document_id,
        extraction_id=anchor.extraction_id,
        fragment_ordinal=anchor.fragment_ordinal,
        source_sha256=anchor.source_sha256,
        extractor_id=anchor.extractor_id,
        extractor_version=anchor.extractor_version,
        fragment_sha256=anchor.fragment_sha256,
        locator_state=anchor.locator_state.value,
        locator=(
            CaseDceSourceLocatorResponse(
                kind=locator.kind.value,
                coordinates=dict(locator.coordinates),
            )
            if locator is not None
            else None
        ),
    )


def build_case_dce_reading_router(
    *,
    runtime,
    security_runtime: ConsultationSecurityRuntime,
) -> APIRouter:
    """Build the authenticated closed DCE-reading route for one Case."""

    router = APIRouter(prefix="/api/v1/cases", tags=["cases"])

    def authorized_context(case_id, authorization):
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        owner_tenant_id = runtime.get_case_tenant_id(case_id=case_id)
        if owner_tenant_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="NOT_FOUND_OR_FORBIDDEN",
            )

        decision = security_runtime.policy.authorize(
            context=context,
            request=AuthorizationRequest(
                action=Capability.CASE_DCE_READ,
                resource=AuthorizationResource(
                    resource_type="CASE_DCE_READING",
                    resource_id=case_id,
                    tenant_id=owner_tenant_id,
                    classification=DataClassification.INTERNAL_OPERATIONAL,
                    case_id=case_id,
                ),
                evaluated_at=datetime.now(tz=UTC),
            ),
        )
        if not decision.allowed:
            if decision.http_status_code == status.HTTP_404_NOT_FOUND:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="NOT_FOUND_OR_FORBIDDEN",
                )
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")

        return context

    @router.get("/{case_id}/dce-reading", response_model=CaseDceReadingResponse)
    def get_case_dce_reading(
        case_id: UUID,
        authorization: str | None = Header(default=None),
    ) -> CaseDceReadingResponse:
        context = authorized_context(case_id, authorization)
        lookup = runtime.get_case_dce_reading(tenant_id=context.tenant_id, case_id=case_id)
        if lookup is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="NOT_FOUND_OR_FORBIDDEN",
            )
        if lookup.availability is not CaseDceReadingAvailability.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="COMMAND_REJECTED",
            )
        if lookup.reading is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="COMMAND_REJECTED",
            )

        reading = lookup.reading
        coverage = getattr(reading, "coverage", None)
        return CaseDceReadingResponse(
            case_id=lookup.case_id,
            work_label=lookup.work_label,
            case_lifecycle=lookup.case_lifecycle,
            commercial_stage=lookup.commercial_stage,
            dce_freshness=lookup.dce_freshness,
            availability=lookup.availability.value,
            dce=CaseDceReadingDceResponse(
                dce_version_id=reading.dce_version_id,
                lifecycle=reading.lifecycle,
                integrity=reading.integrity,
                classification_readiness=reading.classification_readiness,
                analysis_readiness=reading.analysis_readiness,
                source_received_at=reading.source_received_at,
            ),
            coverage=(
                CaseDceCoverageResponse.model_validate(asdict(coverage))
                if coverage is not None
                else None
            ),
            counters=CaseDceReadingCountersResponse(
                total=reading.counters.total,
                pending_human_confirmation=reading.counters.pending_human_confirmation,
                confirmed=reading.counters.confirmed,
                review_required=reading.counters.review_required,
                not_applicable=reading.counters.not_applicable,
            ),
            requirements=[
                CaseDceReadingRequirementResponse(
                    requirement_id=requirement.requirement_id,
                    confirmation_revision=requirement.confirmation_revision,
                    requirement_type=requirement.requirement_type,
                    directive_signal=requirement.directive_signal,
                    confirmation_outcome=requirement.confirmation_outcome,
                    uncertainty_status=requirement.uncertainty_status,
                    document_family=requirement.document_family,
                    source_locator_label=requirement.source_locator_label,
                    source_anchor=_source_anchor_response(requirement.source_anchor),
                    structured_candidate=(
                        CaseDceStructuredCandidateResponse.model_validate(asdict(candidate))
                        if (candidate := getattr(requirement, "structured_candidate", None))
                        is not None
                        else None
                    ),
                )
                for requirement in reading.requirements
            ],
        )

    @router.get(
        "/{case_id}/dce-reading/requirements/{requirement_id}/source",
        response_model=CaseDceRequirementSourceResponse,
    )
    def get_requirement_source(
        case_id: UUID,
        requirement_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
    ):
        context = authorized_context(case_id, authorization)
        lookup = runtime.get_case_dce_reading(
            tenant_id=context.tenant_id, case_id=case_id, source_requirement_id=requirement_id
        )
        if lookup is None or lookup.reading is None:
            raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN")
        item = next(
            (r for r in lookup.reading.requirements if r.requirement_id == requirement_id), None
        )
        if item is None:
            raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN")
        current = lookup.dce_freshness == "CURRENT"
        response.headers["Cache-Control"] = "no-store"
        return CaseDceRequirementSourceResponse(
            case_id=case_id,
            dce_version_id=lookup.reading.dce_version_id,
            requirement_id=item.requirement_id,
            document_family=item.document_family,
            source_locator_label=item.source_locator_label,
            source_anchor=_source_anchor_response(item.source_anchor),
            source_excerpt=getattr(item, "source_excerpt", None) if current else None,
            source_excerpt_state=getattr(item, "source_excerpt_state", "UNKNOWN")
            if current
            else "UNKNOWN",
            source_excerpt_unknown_reason=getattr(
                item, "source_excerpt_unknown_reason", "SOURCE_UNPROVEN"
            )
            if current
            else "SOURCE_UNPROVEN",
        )

    return router

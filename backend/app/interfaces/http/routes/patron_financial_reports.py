"""Patron-only closed reads of immutable published financial reports."""

from __future__ import annotations

import hashlib
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Response, status
from fastapi import Path as ApiPath
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.interfaces.http.dependencies.auth import resolve_bearer_context as _resolve_context
from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
from app.modules.dce.public.contracts import (
    AddFinancialReportLineRequest,
    CreateFinancialReportDraftRequest,
    FinancialReportDraftCreationResponse,
    FinancialReportLineAdditionResponse,
    FinancialReportPublicationResponse,
    PublishFinancialReportRequest,
)
from app.modules.membership.application.buyer_price_draft_commands import (
    ReleaseBuyerPriceCommand,
    SaveBuyerPriceDraftCommand,
)
from app.modules.membership.application.buyer_price_drafts import PatronBuyerPriceDraftService
from app.modules.membership.application.buyer_price_preview import build_buyer_price_preview
from app.modules.membership.application.financial_report import (
    FinancialReportProjection,
    PatronFinancialReportService,
)
from app.modules.membership.application.financial_report_draft import (
    PatronFinancialReportDraftCreationService,
)
from app.modules.membership.application.financial_report_publication import (
    PatronFinancialReportPublicationService,
)
from app.modules.membership.application.native_buyer_price import (
    GenerateNativeBuyerPriceCommand,
    NativePriceGenerationInput,
    ReleaseNativeBuyerPriceCommand,
)
from app.modules.membership.public.buyer_price_contracts import (
    BuyerPriceDraftCatalogResponse,
    BuyerPriceDraftReceipt,
    BuyerPriceDraftVersionResponse,
    BuyerPricePreviewRequest,
    BuyerPricePreviewResponse,
    BuyerPriceReleaseActsResponse,
    BuyerPriceReleaseReceipt,
    ReleaseBuyerPriceRequest,
    SaveBuyerPriceDraftRequest,
)
from app.modules.membership.public.contracts import (
    FinancialMarginCalculationResponse,
    FinancialReportOptionResponse,
    FinancialReportOptionsResponse,
    PatronFinancialReportDraftResponse,
    PatronFinancialReportLineResponse,
    PatronFinancialReportResponse,
    PatronFinancialReportSummaryResponse,
)
from app.modules.pricing.public.declared_margin import (
    BASE_MARGIN_CATEGORIES,
    calculate_declared_base_margin,
)
from app.platform.events.command_contracts import ApplicationCommand
from app.platform.events.dispatcher import (
    CommandExecutionError,
    CommandInProgressError,
    IdempotencyKeyReusedError,
)


class GenerateNativePriceRequest(NativePriceGenerationInput, ApplicationCommand):
    command_type = "GenerateNativeBuyerPrice"


def _margin_calculation(report: FinancialReportProjection) -> FinancialMarginCalculationResponse:
    calculation = calculate_declared_base_margin(
        [(line.category, line.amount_minor) for line in report.lines]
    )
    return FinancialMarginCalculationResponse(
        **asdict(calculation),
        basis_line_ids=[
            line.line_id for line in report.lines if line.category in BASE_MARGIN_CATEGORIES
        ],
    )


def build_patron_financial_report_router(
    *,
    service: PatronFinancialReportService,
    line_service,
    draft_creation_service: PatronFinancialReportDraftCreationService,
    publication_service: PatronFinancialReportPublicationService,
    security_runtime: ConsultationSecurityRuntime,
    price_draft_service: PatronBuyerPriceDraftService | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/patron", tags=["patron-financial-reports"])

    def price_service():
        if price_draft_service is None:
            raise HTTPException(status_code=503, detail="PRIVATE_PRICE_DRAFTS_UNAVAILABLE")
        return price_draft_service

    def price_error(error):
        code = str(error)
        if isinstance(error, PermissionError) or code in {"FORBIDDEN", "NOT_FOUND_OR_FORBIDDEN"}:
            return HTTPException(
                status_code=404 if code == "NOT_FOUND_OR_FORBIDDEN" else 403,
                detail="NOT_FOUND_OR_FORBIDDEN"
                if code == "NOT_FOUND_OR_FORBIDDEN"
                else "FORBIDDEN",
            )
        if (
            isinstance(error, (IdempotencyKeyReusedError, CommandInProgressError))
            or code == "VERSION_CONFLICT"
        ):
            return HTTPException(
                status_code=409,
                detail="VERSION_CONFLICT" if code == "VERSION_CONFLICT" else "IDEMPOTENCY_CONFLICT",
            )
        return HTTPException(status_code=422, detail="PRIVATE_PRICE_DRAFT_REJECTED")

    @router.post(
        "/cases/{case_id}/financial-reports/{report_id}/buyer-price-drafts",
        response_model=BuyerPriceDraftReceipt,
    )
    def save_buyer_price_draft(
        case_id: UUID,
        report_id: UUID,
        request: SaveBuyerPriceDraftRequest,
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            result = price_service().save(
                actor=actor,
                command=SaveBuyerPriceDraftCommand(
                    **request.model_dump(), case_id=case_id, report_id=report_id
                ),
                now=datetime.now(tz=UTC),
            )
        except (PermissionError, CommandExecutionError) as error:
            raise price_error(error) from error
        body = BuyerPriceDraftReceipt(
            command_id=result.command_id,
            idempotency_key=result.idempotency_key,
            result_code=result.result_code,
            aggregate_refs=list(result.aggregate_refs),
            event_ids=list(result.event_ids),
            replayed=result.replayed,
        )
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=body.model_dump(mode="json"),
            headers={"Cache-Control": "no-store"},
        )

    @router.get(
        "/cases/{case_id}/buyer-price-drafts", response_model=BuyerPriceDraftCatalogResponse
    )
    def list_buyer_price_drafts(
        case_id: UUID, response: Response, authorization: str | None = Header(default=None)
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            items = price_service().list_versions(
                actor=actor, case_id=case_id, now=datetime.now(tz=UTC)
            )
        except PermissionError as error:
            raise price_error(error) from error
        response.headers["Cache-Control"] = "no-store"
        return BuyerPriceDraftCatalogResponse.model_validate(
            {"case_id": case_id, "items": [asdict(item) for item in items]}
        )

    @router.get(
        "/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}",
        response_model=BuyerPriceDraftVersionResponse,
    )
    def read_buyer_price_draft(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        response: Response,
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        if version < 1:
            raise HTTPException(status_code=422, detail="INVALID_VERSION")
        try:
            view = price_service().read_version(
                actor=actor,
                case_id=case_id,
                document_id=document_id,
                version=version,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            raise price_error(error) from error
        response.headers["Cache-Control"] = "no-store"
        return BuyerPriceDraftVersionResponse.model_validate(asdict(view))

    @router.get(
        "/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}/releases",
        response_model=BuyerPriceReleaseActsResponse,
    )
    def read_buyer_price_release_acts(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            items = price_service().list_releases(
                actor=actor,
                case_id=case_id,
                document_id=document_id,
                version=version,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            raise price_error(error) from error
        body = BuyerPriceReleaseActsResponse.model_validate(
            {
                "case_id": case_id,
                "document_id": document_id,
                "version": version,
                "items": list(items),
            }
        )
        return JSONResponse(
            content=body.model_dump(mode="json"), headers={"Cache-Control": "no-store"}
        )

    @router.post(
        "/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}/releases",
        response_model=BuyerPriceReleaseReceipt,
    )
    def record_buyer_price_release(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        request: ReleaseBuyerPriceRequest,
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            result = price_service().release(
                actor=actor,
                command=ReleaseBuyerPriceCommand(
                    **request.model_dump(),
                    case_id=case_id,
                    document_id=document_id,
                    version=version,
                ),
                now=datetime.now(tz=UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        receipt = BuyerPriceReleaseReceipt.model_validate(
            {
                "command_id": result.command_id,
                "idempotency_key": result.idempotency_key,
                "result_code": result.result_code,
                "aggregate_refs": list(result.aggregate_refs),
                "event_ids": list(result.event_ids),
                "replayed": result.replayed,
            }
        )
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=receipt.model_dump(mode="json"),
            headers={"Cache-Control": "no-store"},
        )

    @router.get(
        "/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}/commercial-review-context"
    )
    def commercial_price_context(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        response: Response,
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            result = price_service().read_commercial_review_context(
                actor=actor,
                case_id=case_id,
                document_id=document_id,
                version=version,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            raise price_error(error) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        response.headers["Cache-Control"] = "no-store"
        return result

    @router.get(
        "/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}/commercial-review"
    )
    def read_commercial_price_review(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        authorization: str | None = Header(default=None),
    ) -> Response:
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            content = price_service().read_commercial_review(
                actor=actor,
                case_id=case_id,
                document_id=document_id,
                version=version,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            raise price_error(error) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return Response(
            content=content,
            media_type="application/json",
            headers={
                "Cache-Control": "no-store",
                "X-Content-SHA256": hashlib.sha256(content).hexdigest(),
                "X-Content-Type-Options": "nosniff",
            },
        )

    @router.get("/cases/{case_id}/buyer-price-drafts/{document_id}/versions/{version}/file")
    def download_private_buyer_price(
        case_id: UUID,
        document_id: UUID,
        version: Annotated[int, ApiPath(ge=1, le=2_147_483_647)],
        authorization: str | None = Header(default=None),
    ):
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        if version < 1:
            raise HTTPException(status_code=422, detail="INVALID_VERSION")
        try:
            content, digest = price_service().read_file(
                actor=actor,
                case_id=case_id,
                document_id=document_id,
                version=version,
                now=datetime.now(tz=UTC),
            )
        except (PermissionError, CommandExecutionError) as error:
            raise price_error(error) from error
        return Response(
            content=content,
            media_type="application/json",
            headers={
                "Cache-Control": "no-store",
                "Content-Disposition": f'attachment; filename="prix-prive-v{version}.json"',
                "X-Content-SHA256": digest,
                "X-Content-Type-Options": "nosniff",
            },
        )

    @router.post(
        "/cases/{case_id}/financial-reports/{report_id}/buyer-price-preview",
        response_model=BuyerPricePreviewResponse,
    )
    def preview_buyer_price(
        case_id: UUID,
        report_id: UUID,
        request: BuyerPricePreviewRequest,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> BuyerPricePreviewResponse:
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            report = service.get(
                actor=actor, case_id=case_id, report_id=report_id, now=datetime.now(tz=UTC)
            )
            if report.case_id != case_id or report.report_id != report_id:
                raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
            preview = build_buyer_price_preview(
                report, request.expected_revision, [item.selection() for item in request.items]
            )
        except PermissionError as error:
            missing = str(error) == "NOT_FOUND_OR_FORBIDDEN"
            raise HTTPException(
                status_code=404 if missing else 403,
                detail="NOT_FOUND_OR_FORBIDDEN" if missing else "FORBIDDEN",
            ) from error
        except ValueError as error:
            conflict = str(error) == "VERSION_CONFLICT"
            raise HTTPException(
                status_code=409 if conflict else 422,
                detail="VERSION_CONFLICT" if conflict else "PREVIEW_REJECTED",
            ) from error
        response.headers["Cache-Control"] = "no-store"
        return BuyerPricePreviewResponse.model_validate(preview)

    @router.get("/cases/{case_id}/financial-reports", response_model=FinancialReportOptionsResponse)
    def list_financial_reports(
        case_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> FinancialReportOptionsResponse:
        actor = _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )
        try:
            rows = service.list_reports(actor=actor, case_id=case_id, now=datetime.now(tz=UTC))
        except PermissionError as error:
            code = (
                "NOT_FOUND_OR_FORBIDDEN" if str(error) == "NOT_FOUND_OR_FORBIDDEN" else "FORBIDDEN"
            )
            raise HTTPException(
                status_code=404 if code == "NOT_FOUND_OR_FORBIDDEN" else 403, detail=code
            ) from error
        response.headers["Cache-Control"] = "no-store"
        return FinancialReportOptionsResponse(
            case_id=case_id,
            coverage="PARTIAL",
            items=[FinancialReportOptionResponse(**asdict(row)) for row in rows],
        )

    @router.post(
        "/cases/{case_id}/financial-reports/drafts",
        status_code=status.HTTP_201_CREATED,
        response_model=FinancialReportDraftCreationResponse,
        responses={
            200: {"description": "Rejeu idempotent de la création."},
            401: {"description": "Bearer absent, invalide ou expiré."},
            403: {"description": "Création financière réservée au patron."},
            404: {"description": "Affaire absente ou hors tenant."},
            409: {"description": "Conflit d’idempotence."},
            422: {"description": "Invariant de création refusé."},
        },
    )
    def create_financial_report_draft(
        case_id: UUID,
        request: CreateFinancialReportDraftRequest,
        authorization: str | None = Header(default=None),
    ) -> FinancialReportDraftCreationResponse:
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        try:
            result = draft_creation_service.create(
                actor=context,
                command=request.to_command(case_id=case_id),
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=403, detail="FORBIDDEN") from error
        except (IdempotencyKeyReusedError, CommandInProgressError) as error:
            raise HTTPException(status_code=409, detail="IDEMPOTENCY_CONFLICT") from error
        except CommandExecutionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=422, detail="COMMAND_REJECTED") from error
        receipt = FinancialReportDraftCreationResponse(
            command_id=result.command_id,
            idempotency_key=result.idempotency_key,
            result_code=result.result_code,
            aggregate_refs=list(result.aggregate_refs),
            event_ids=list(result.event_ids),
            replayed=result.replayed,
        )
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=receipt.model_dump(mode="json"),
        )

    @router.post(
        "/cases/{case_id}/financial-reports/{report_id}/lines",
        status_code=status.HTTP_201_CREATED,
        response_model=FinancialReportLineAdditionResponse,
        responses={
            200: {"description": "Rejeu idempotent de l’ajout."},
            401: {"description": "Bearer absent, invalide ou expiré."},
            403: {"description": "Écriture financière réservée au patron."},
            404: {"description": "Rapport absent ou hors tenant."},
            409: {"description": "Conflit de révision ou d’idempotence."},
            422: {"description": "Snapshot publié ou invariant de ligne refusé."},
        },
    )
    def add_financial_report_line(
        case_id: UUID,
        report_id: UUID,
        request: AddFinancialReportLineRequest,
        authorization: str | None = Header(default=None),
    ) -> FinancialReportLineAdditionResponse:
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        try:
            result = line_service.add_line(
                actor=context,
                command=request.to_command(case_id=case_id, report_id=report_id),
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=403, detail="FORBIDDEN") from error
        except (IdempotencyKeyReusedError, CommandInProgressError) as error:
            raise HTTPException(status_code=409, detail="IDEMPOTENCY_CONFLICT") from error
        except CommandExecutionError as error:
            if str(error) == "VERSION_CONFLICT":
                raise HTTPException(status_code=409, detail="VERSION_CONFLICT") from error
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=422, detail="COMMAND_REJECTED") from error
        receipt = FinancialReportLineAdditionResponse(
            command_id=result.command_id,
            idempotency_key=result.idempotency_key,
            result_code=result.result_code,
            aggregate_refs=list(result.aggregate_refs),
            event_ids=list(result.event_ids),
            replayed=result.replayed,
        )
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=receipt.model_dump(mode="json"),
        )

    @router.post(
        "/cases/{case_id}/financial-reports/{report_id}/publications",
        status_code=status.HTTP_201_CREATED,
        response_model=FinancialReportPublicationResponse,
        responses={
            200: {"description": "Rejeu idempotent de la publication."},
            401: {"description": "Bearer absent, invalide ou expiré."},
            403: {"description": "Publication financière réservée au patron."},
            404: {"description": "Rapport absent ou hors tenant."},
            409: {"description": "Conflit de révision ou d’idempotence."},
            422: {"description": "Invariant de publication refusé."},
        },
    )
    def publish_financial_report(
        case_id: UUID,
        report_id: UUID,
        request: PublishFinancialReportRequest,
        authorization: str | None = Header(default=None),
    ) -> FinancialReportPublicationResponse:
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        try:
            result = publication_service.publish(
                actor=context,
                command=request.to_command(case_id=case_id, report_id=report_id),
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=403, detail="FORBIDDEN") from error
        except (IdempotencyKeyReusedError, CommandInProgressError) as error:
            raise HTTPException(status_code=409, detail="IDEMPOTENCY_CONFLICT") from error
        except CommandExecutionError as error:
            if str(error) == "VERSION_CONFLICT":
                raise HTTPException(status_code=409, detail="VERSION_CONFLICT") from error
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(status_code=404, detail="NOT_FOUND_OR_FORBIDDEN") from error
            raise HTTPException(status_code=422, detail="COMMAND_REJECTED") from error
        receipt = FinancialReportPublicationResponse(
            command_id=result.command_id,
            idempotency_key=result.idempotency_key,
            result_code=result.result_code,
            aggregate_refs=list(result.aggregate_refs),
            event_ids=list(result.event_ids),
            replayed=result.replayed,
        )
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=receipt.model_dump(mode="json"),
        )

    @router.get(
        "/cases/{case_id}/financial-reports/{report_id}/draft",
        response_model=PatronFinancialReportDraftResponse,
        responses={
            401: {"description": "Bearer absent, invalide ou expiré."},
            403: {"description": "Accès financier patron insuffisant."},
            404: {"description": "Brouillon absent, publié ou hors tenant."},
            422: {"description": "UUID invalide."},
        },
    )
    def get_financial_report_draft(
        case_id: UUID,
        report_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> PatronFinancialReportDraftResponse:
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        try:
            report = service.get_draft(
                actor=context,
                case_id=case_id,
                report_id=report_id,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="NOT_FOUND_OR_FORBIDDEN",
                ) from error
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="FORBIDDEN",
            ) from error
        response.headers["Cache-Control"] = "no-store"
        return PatronFinancialReportDraftResponse(
            report_id=report.report_id,
            case_id=report.case_id,
            status="DRAFT",
            aggregate_revision=report.aggregate_revision,
            currency_code=report.currency_code,
            calculated_at=report.calculated_at,
            ruleset_version=report.ruleset_version,
            summary=PatronFinancialReportSummaryResponse(**report.summary),
            lines=[PatronFinancialReportLineResponse(**asdict(line)) for line in report.lines],
            margin_calculation=_margin_calculation(report),
        )

    @router.get(
        "/cases/{case_id}/financial-reports/{report_id}",
        response_model=PatronFinancialReportResponse,
        responses={
            401: {"description": "Bearer absent, invalide ou expiré."},
            403: {"description": "Accès financier patron insuffisant."},
            404: {"description": "Rapport absent, non publié ou hors tenant."},
            422: {"description": "UUID invalide."},
        },
    )
    def get_financial_report(
        case_id: UUID,
        report_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
    ) -> PatronFinancialReportResponse:
        context = _resolve_context(
            authorization=authorization,
            context_resolver=security_runtime.context_resolver,
        )
        try:
            report = service.get(
                actor=context,
                case_id=case_id,
                report_id=report_id,
                now=datetime.now(tz=UTC),
            )
        except PermissionError as error:
            if str(error) == "NOT_FOUND_OR_FORBIDDEN":
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="NOT_FOUND_OR_FORBIDDEN",
                ) from error
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="FORBIDDEN",
            ) from error
        response.headers["Cache-Control"] = "no-store"
        return PatronFinancialReportResponse(
            report_id=report.report_id,
            case_id=report.case_id,
            status="PUBLISHED",
            aggregate_revision=report.aggregate_revision,
            currency_code=report.currency_code,
            calculated_at=report.calculated_at,
            ruleset_version=report.ruleset_version,
            summary=PatronFinancialReportSummaryResponse(**report.summary),
            lines=[PatronFinancialReportLineResponse(**asdict(line)) for line in report.lines],
            margin_calculation=_margin_calculation(report),
        )

    def native_actor(authorization):
        return _resolve_context(
            authorization=authorization, context_resolver=security_runtime.context_resolver
        )

    @router.get("/cases/{case_id}/native-price-templates")
    def native_templates(case_id: UUID, authorization: str | None = Header(default=None)):
        try:
            result = price_service().native_templates(
                actor=native_actor(authorization), case_id=case_id, now=datetime.now(UTC)
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return JSONResponse(content=result, headers={"Cache-Control": "no-store"})

    @router.get("/cases/{case_id}/native-price-templates/{document_id}")
    def native_template(
        case_id: UUID, document_id: UUID, authorization: str | None = Header(default=None)
    ):
        try:
            result = price_service().inspect_native_template(
                actor=native_actor(authorization),
                case_id=case_id,
                document_id=document_id,
                now=datetime.now(UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError, OSError) as error:
            raise price_error(error) from error
        return JSONResponse(content=result, headers={"Cache-Control": "no-store"})

    @router.get("/cases/{case_id}/native-price-drafts")
    def native_versions(case_id: UUID, authorization: str | None = Header(default=None)):
        try:
            result = price_service().native_versions(
                actor=native_actor(authorization), case_id=case_id, now=datetime.now(UTC)
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return JSONResponse(content=jsonable_encoder(result), headers={"Cache-Control": "no-store"})

    @router.post("/cases/{case_id}/native-price-drafts")
    def native_generate(
        case_id: UUID,
        request: GenerateNativePriceRequest,
        authorization: str | None = Header(default=None),
    ):
        try:
            result = price_service().execute_native(
                actor=native_actor(authorization),
                command=GenerateNativeBuyerPriceCommand(
                    **{**request.model_dump(), "case_id": case_id}
                ),
                now=datetime.now(UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=jsonable_encoder(result),
            headers={"Cache-Control": "no-store"},
        )

    @router.get("/cases/{case_id}/native-price-drafts/{artifact_id}")
    def native_read(
        case_id: UUID, artifact_id: UUID, authorization: str | None = Header(default=None)
    ):
        try:
            result = price_service().native_artifact(
                actor=native_actor(authorization),
                case_id=case_id,
                artifact_id=artifact_id,
                now=datetime.now(UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return JSONResponse(content=jsonable_encoder(result), headers={"Cache-Control": "no-store"})

    @router.get("/cases/{case_id}/native-price-drafts/{artifact_id}/file")
    def native_file(
        case_id: UUID, artifact_id: UUID, authorization: str | None = Header(default=None)
    ):
        try:
            content, sha = price_service().native_file(
                actor=native_actor(authorization),
                case_id=case_id,
                artifact_id=artifact_id,
                now=datetime.now(UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Cache-Control": "no-store",
                "X-Content-SHA256": sha,
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": 'attachment; filename="buyer-price.xlsx"',
            },
        )

    @router.post("/cases/{case_id}/native-price-drafts/{artifact_id}/releases")
    def native_release(
        case_id: UUID,
        artifact_id: UUID,
        request: ReleaseBuyerPriceRequest,
        authorization: str | None = Header(default=None),
    ):
        try:
            result = price_service().execute_native(
                actor=native_actor(authorization),
                command=ReleaseNativeBuyerPriceCommand(
                    **{**request.model_dump(), "case_id": case_id, "artifact_id": artifact_id}
                ),
                now=datetime.now(UTC),
            )
        except (PermissionError, CommandExecutionError, ValueError) as error:
            raise price_error(error) from error
        return JSONResponse(
            status_code=200 if result.replayed else 201,
            content=jsonable_encoder(result),
            headers={"Cache-Control": "no-store"},
        )

    return router

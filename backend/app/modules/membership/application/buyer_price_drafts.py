"""Patron-only private price history; saving does not release any financial data."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.membership.application.buyer_price_draft_commands import (
    ReleaseBuyerPriceCommand,
    SaveBuyerPriceDraftCommand,
)
from app.modules.membership.application.buyer_price_preview import project_commercial_price
from app.modules.membership.application.native_buyer_price import (
    GenerateNativeBuyerPriceCommand,
    NativeBuyerPriceReader,
    ReleaseNativeBuyerPriceCommand,
)
from app.platform.events.dispatcher import CommandContext, CommandDispatcher, DispatchResult
from app.platform.security.authorization import (
    AuthorizationPolicyPort,
    AuthorizationRequest,
    AuthorizationResource,
)
from app.platform.security.capabilities import Capability
from app.platform.security.context import ActorContext, ActorKind, DataClassification


@dataclass(frozen=True, slots=True)
class BuyerPriceDraftReference:
    document_id: UUID
    version: int
    report_id: UUID
    report_revision: int
    content_sha256: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class BuyerPriceDraftView:
    reference: BuyerPriceDraftReference
    source_state: str
    preview: dict | None
    case_revision: int | None = None


class BuyerPriceDraftReader(Protocol):
    def list_references(
        self, *, actor: ActorContext, case_id: UUID
    ) -> tuple[BuyerPriceDraftReference, ...] | None: ...
    def get_version(
        self,
        *,
        actor: ActorContext,
        case_id: UUID,
        document_id: UUID,
        version: int,
        current_only: bool = False,
    ) -> BuyerPriceDraftView | None: ...
    def get_file(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int
    ) -> tuple[bytes, str] | None: ...
    def list_release_acts(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int
    ) -> tuple[dict, ...] | None: ...


class PatronBuyerPriceDraftService:
    def __init__(
        self,
        *,
        reader: BuyerPriceDraftReader,
        dispatcher: CommandDispatcher,
        policy: AuthorizationPolicyPort,
        native_reader: NativeBuyerPriceReader | None = None,
    ):
        self._reader = reader
        self._dispatcher = dispatcher
        self._policy = policy
        self._native_reader = native_reader

    def _authorize(
        self, actor: ActorContext, case_id: UUID, now: datetime, *, write=False, release=False
    ):
        if actor.actor_kind is not ActorKind.PATRON_ADMIN or actor.membership_id is None:
            raise PermissionError("FORBIDDEN")
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.FINANCIAL_REPORT_PUBLISH
                if release
                else Capability.FINANCIAL_REPORT_CREATE
                if write
                else Capability.FINANCIAL_REPORT_READ,
                resource=AuthorizationResource(
                    resource_type="CASE_FINANCIAL_REPORT",
                    resource_id=case_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.FINANCIAL_PRIVATE,
                    case_id=case_id,
                ),
                evaluated_at=now,
            ),
        )
        if not decision.allowed:
            raise PermissionError("FORBIDDEN")

    def save(
        self, *, actor: ActorContext, command: SaveBuyerPriceDraftCommand, now: datetime
    ) -> DispatchResult:
        self._authorize(actor, command.case_id, now, write=True)
        return self._dispatcher.dispatch(
            command=command,
            context=CommandContext(
                tenant_id=actor.tenant_id,
                actor_id=actor.actor_id,
                actor_kind=actor.actor_kind.value,
                received_at=now,
                identity_id=actor.identity_id,
                membership_id=actor.membership_id,
                session_id=actor.session_id,
                case_id=command.case_id,
                correlation_id=actor.correlation_id,
            ),
        )

    def list_versions(self, *, actor: ActorContext, case_id: UUID, now: datetime):
        self._authorize(actor, case_id, now)
        result = self._reader.list_references(actor=actor, case_id=case_id)
        if result is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        return result

    def read_version(
        self,
        *,
        actor: ActorContext,
        case_id: UUID,
        document_id: UUID,
        version: int,
        now: datetime,
        current_only: bool = False,
    ):
        self._authorize(actor, case_id, now)
        result = self._reader.get_version(
            actor=actor,
            case_id=case_id,
            document_id=document_id,
            version=version,
            current_only=current_only,
        )
        if result is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        return result

    def read_file(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int, now: datetime
    ):
        self._authorize(actor, case_id, now)
        result = self._reader.get_file(
            actor=actor, case_id=case_id, document_id=document_id, version=version
        )
        if result is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        return result

    def read_commercial_review(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int, now: datetime
    ) -> bytes:
        view = self.read_version(
            actor=actor,
            case_id=case_id,
            document_id=document_id,
            version=version,
            now=now,
            current_only=True,
        )
        if view.source_state != "EXACT_PUBLISHED" or view.preview is None:
            raise ValueError("BUYER_PRICE_SOURCE_UNKNOWN")
        return project_commercial_price(view.preview)

    def release(
        self, *, actor: ActorContext, command: ReleaseBuyerPriceCommand, now: datetime
    ) -> DispatchResult:
        self._authorize(actor, command.case_id, now, release=True)
        return self._dispatcher.dispatch(
            command=command,
            context=CommandContext(
                tenant_id=actor.tenant_id,
                actor_id=actor.actor_id,
                actor_kind=actor.actor_kind.value,
                received_at=now,
                identity_id=actor.identity_id,
                membership_id=actor.membership_id,
                session_id=actor.session_id,
                case_id=command.case_id,
                correlation_id=actor.correlation_id,
            ),
        )

    def list_releases(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int, now: datetime
    ):
        self._authorize(actor, case_id, now)
        result = self._reader.list_release_acts(
            actor=actor, case_id=case_id, document_id=document_id, version=version
        )
        if result is None:
            raise PermissionError("NOT_FOUND_OR_FORBIDDEN")
        return result

    def read_commercial_review_context(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, version: int, now: datetime
    ):
        view = self.read_version(
            actor=actor,
            case_id=case_id,
            document_id=document_id,
            version=version,
            now=now,
            current_only=True,
        )
        if (
            view.source_state != "EXACT_PUBLISHED"
            or view.preview is None
            or view.case_revision is None
        ):
            raise ValueError("BUYER_PRICE_SOURCE_UNKNOWN")
        content = project_commercial_price(view.preview)
        return {
            "case_id": str(case_id),
            "document_id": str(document_id),
            "version": version,
            "case_revision": view.case_revision,
            "private_sha256": view.reference.content_sha256,
            "commercial_sha256": hashlib.sha256(content).hexdigest(),
            "content": content.decode("utf-8"),
        }

    def _authorize_native_source(self, actor: ActorContext, case_id: UUID, now: datetime):
        decision = self._policy.authorize(
            context=actor,
            request=AuthorizationRequest(
                action=Capability.CASE_DCE_READ,
                resource=AuthorizationResource(
                    resource_type="CASE_DCE_READING",
                    resource_id=case_id,
                    tenant_id=actor.tenant_id,
                    classification=DataClassification.INTERNAL_OPERATIONAL,
                    case_id=case_id,
                ),
                evaluated_at=now,
            ),
        )
        if not decision.allowed:
            raise PermissionError("FORBIDDEN")

    def _native(self) -> NativeBuyerPriceReader:
        if self._native_reader is None:
            raise ValueError("NATIVE_PRICE_UNAVAILABLE")
        return self._native_reader

    def native_templates(self, *, actor: ActorContext, case_id: UUID, now: datetime):
        self._authorize(actor, case_id, now)
        self._authorize_native_source(actor, case_id, now)
        return self._native().templates(actor=actor, case_id=case_id)

    def inspect_native_template(
        self, *, actor: ActorContext, case_id: UUID, document_id: UUID, now: datetime
    ):
        self._authorize(actor, case_id, now)
        self._authorize_native_source(actor, case_id, now)
        return self._native().inspect(actor=actor, case_id=case_id, document_id=document_id)

    def native_versions(self, *, actor: ActorContext, case_id: UUID, now: datetime):
        self._authorize(actor, case_id, now)
        self._authorize_native_source(actor, case_id, now)
        return self._native().list_versions(actor=actor, case_id=case_id)

    def native_artifact(
        self, *, actor: ActorContext, case_id: UUID, artifact_id: UUID, now: datetime
    ):
        self._authorize(actor, case_id, now)
        self._authorize_native_source(actor, case_id, now)
        return self._native().get(actor=actor, case_id=case_id, artifact_id=artifact_id)

    def native_file(self, *, actor: ActorContext, case_id: UUID, artifact_id: UUID, now: datetime):
        self._authorize(actor, case_id, now)
        self._authorize_native_source(actor, case_id, now)
        return self._native().file(actor=actor, case_id=case_id, artifact_id=artifact_id)

    def execute_native(
        self,
        *,
        actor: ActorContext,
        command: GenerateNativeBuyerPriceCommand | ReleaseNativeBuyerPriceCommand,
        now: datetime,
    ):
        self._authorize(
            actor,
            command.case_id,
            now,
            write=isinstance(command, GenerateNativeBuyerPriceCommand),
            release=isinstance(command, ReleaseNativeBuyerPriceCommand),
        )
        self._authorize_native_source(actor, command.case_id, now)
        self._native()
        return self._dispatcher.dispatch(
            command=command,
            context=CommandContext(
                tenant_id=actor.tenant_id,
                actor_id=actor.actor_id,
                actor_kind=actor.actor_kind.value,
                received_at=now,
                identity_id=actor.identity_id,
                membership_id=actor.membership_id,
                session_id=actor.session_id,
                case_id=command.case_id,
                correlation_id=actor.correlation_id,
            ),
        )

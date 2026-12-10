"""Server-side authentication context resolution from short-lived access tokens."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from app.platform.security.capabilities import Capability, capabilities_for
from app.platform.security.context import (
    ActorContext,
    ActorKind,
    AssignmentScope,
    DataClassification,
    MembershipState,
    OperationalProfile,
)
from app.platform.security.models import (
    AuthSessionRecord,
    CaseAssignmentRecord,
    IdentityRecord,
    TenantDelegationRecord,
    TenantMembershipRecord,
)
from app.platform.security.tokens import AccessTokenRejectedError, JwtAccessTokenCodec

_SESSION_IDLE_TIMEOUT = timedelta(hours=8)


class Clock(Protocol):
    """Returns the current timezone-aware instant."""

    def now(self) -> datetime: ...


class UnauthenticatedError(Exception):
    """Neutral refusal for missing, malformed, stale or revoked authentication."""

    def __init__(self) -> None:
        super().__init__("UNAUTHENTICATED")


@dataclass(frozen=True, slots=True)
class AuthenticationContextResolver:
    """Resolves trusted actor facts from JWT claims and current server state."""

    session_factory: sessionmaker[Session]
    access_tokens: JwtAccessTokenCodec
    clock: Clock

    def resolve(self, *, access_token: str) -> ActorContext:
        """Retry one aborted context transaction, never an application action."""
        try:
            return self._resolve_once(access_token=access_token)
        except sa.exc.OperationalError as error:
            if getattr(error.orig, "sqlstate", None) not in {"40P01", "40001"}:
                raise
        return self._resolve_once(access_token=access_token)

    def _resolve_once(self, *, access_token: str) -> ActorContext:
        """Verify JWT and authoritative session state before creating ActorContext."""
        try:
            claims = self.access_tokens.decode(access_token)
        except AccessTokenRejectedError as error:
            raise UnauthenticatedError() from error

        now = self._now()
        rejected = False
        resolved_context: ActorContext | None = None
        with self.session_factory.begin() as session:
            auth_session = session.scalar(
                sa.select(AuthSessionRecord)
                .where(
                    AuthSessionRecord.id == claims.session_id,
                    AuthSessionRecord.identity_id == claims.subject,
                    AuthSessionRecord.token_version == claims.token_version,
                )
                .with_for_update()
            )
            row: tuple[AuthSessionRecord, TenantMembershipRecord, IdentityRecord] | None = None
            if auth_session is not None:
                # Pin the mutable session, then read protected references in explicit M -> I order.
                membership = session.scalar(
                    sa.select(TenantMembershipRecord)
                    .where(
                        TenantMembershipRecord.id == auth_session.membership_id,
                        TenantMembershipRecord.tenant_id == auth_session.tenant_id,
                        TenantMembershipRecord.identity_id == auth_session.identity_id,
                    )
                    .with_for_update(read=True)
                )
                identity = session.scalar(
                    sa.select(IdentityRecord)
                    .where(IdentityRecord.id == auth_session.identity_id)
                    .with_for_update(read=True)
                )
                if membership is not None and identity is not None:
                    row = auth_session, membership, identity
            if row is None:
                rejected = True
            else:
                auth_session, membership, identity = row
                is_active = (
                    auth_session.state == "ACTIVE"
                    and membership.state == "ACTIVE"
                    and identity.lifecycle == "ACTIVE"
                    and now < auth_session.expires_at
                    and now < auth_session.absolute_expires_at
                )
                if not is_active:
                    if auth_session.state == "ACTIVE" and now >= auth_session.expires_at:
                        auth_session.state = "EXPIRED"
                    rejected = True
                else:
                    auth_session.last_seen_at = now
                    auth_session.expires_at = min(
                        now + _SESSION_IDLE_TIMEOUT,
                        auth_session.absolute_expires_at,
                    )
                    try:
                        actor_kind = ActorKind(membership.role)
                        operational_profile = (
                            OperationalProfile(membership.operational_profile)
                            if membership.operational_profile is not None
                            else None
                        )
                    except ValueError:
                        rejected = True
                    else:
                        assignment_scopes = self._active_assignment_scopes(
                            session=session,
                            tenant_id=membership.tenant_id,
                            membership_id=membership.id,
                            actor_kind=actor_kind,
                            now=now,
                        )
                        delegated_capabilities, delegated_case_ids = self._active_delegation_scope(
                            session=session,
                            tenant_id=membership.tenant_id,
                            membership_id=membership.id,
                            actor_kind=actor_kind,
                            now=now,
                        )
                        resolved_context = ActorContext(
                            actor_id=identity.id,
                            identity_id=identity.id,
                            tenant_id=membership.tenant_id,
                            membership_id=membership.id,
                            actor_kind=actor_kind,
                            membership_state=MembershipState.ACTIVE,
                            capabilities=capabilities_for(
                                actor_kind, delegated_capabilities=delegated_capabilities
                            ),
                            assigned_case_ids=frozenset(
                                scope.case_id for scope in assignment_scopes
                            ),
                            session_id=auth_session.id,
                            authenticated_at=auth_session.issued_at,
                            mfa_verified_at=auth_session.mfa_verified_at,
                            correlation_id=uuid4(),
                            assignment_scopes=assignment_scopes,
                            operational_profile=operational_profile,
                            delegated_case_ids=delegated_case_ids,
                        )

        if rejected or resolved_context is None:
            raise UnauthenticatedError()
        return resolved_context

    @staticmethod
    def _active_delegation_scope(
        *,
        session: Session,
        tenant_id,
        membership_id,
        actor_kind: ActorKind,
        now: datetime,
    ) -> tuple[frozenset[str], frozenset]:
        if actor_kind is not ActorKind.PATRON_DELEGATE:
            return frozenset(), frozenset()
        records = session.scalars(
            sa.select(TenantDelegationRecord).where(
                TenantDelegationRecord.tenant_id == tenant_id,
                TenantDelegationRecord.delegatee_membership_id == membership_id,
                TenantDelegationRecord.state == "ACTIVE",
                TenantDelegationRecord.starts_at <= now,
                TenantDelegationRecord.expires_at > now,
            )
        )
        capabilities: set[str] = set()
        case_ids = set()
        for record in records:
            capabilities.update(record.capabilities_json)
            case_ids.update(record.case_ids_json)
        from uuid import UUID as UUIDType

        return frozenset(capabilities), frozenset(UUIDType(value) for value in case_ids)

    @staticmethod
    def _active_assignment_scopes(
        *,
        session: Session,
        tenant_id,
        membership_id,
        actor_kind: ActorKind,
        now: datetime,
    ) -> tuple[AssignmentScope, ...]:
        if actor_kind is not ActorKind.COLLABORATEUR:
            return ()
        records = session.scalars(
            sa.select(CaseAssignmentRecord).where(
                CaseAssignmentRecord.tenant_id == tenant_id,
                CaseAssignmentRecord.membership_id == membership_id,
                CaseAssignmentRecord.state == "ACTIVE",
                CaseAssignmentRecord.starts_at <= now,
                sa.or_(
                    CaseAssignmentRecord.ends_at.is_(None),
                    CaseAssignmentRecord.ends_at > now,
                ),
            )
        )
        scopes: list[AssignmentScope] = []
        for record in records:
            actions = frozenset(
                action
                for action in record.scope_actions_json
                if action in Capability._value2member_map_
            )
            classifications = frozenset(
                DataClassification(value)
                for value in record.scope_classifications_json
                if value in DataClassification._value2member_map_
            )
            if actions and classifications:
                scopes.append(
                    AssignmentScope(
                        case_id=record.case_id,
                        allowed_actions=actions,
                        allowed_classifications=classifications,
                    )
                )
        return tuple(scopes)

    def _now(self) -> datetime:
        current = self.clock.now()
        if current.tzinfo is None:
            raise ValueError("authentication context clock must return a timezone-aware timestamp")
        return current.astimezone(UTC)

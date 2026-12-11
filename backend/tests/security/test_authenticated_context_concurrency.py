"""Authentication cooperates with protected reads and retains authoritative security facts."""

from concurrent.futures import Future
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from typing import cast

import pytest
import sqlalchemy as sa
from app.modules.membership.infrastructure.buyer_price_drafts import _require_owner
from app.platform.security.authenticated_context import UnauthenticatedError
from app.platform.security.context import ActorKind
from app.platform.security.models import AuthSessionRecord, IdentityRecord, TenantMembershipRecord
from sqlalchemy.orm import Session, sessionmaker

from tests.security.test_authenticated_context_capabilities import (
    NOW,
    _resolver,
    _seed_collaborator_assignment,
)


@pytest.fixture
def auth(database_engine, session_factory):
    tenant, identity, member, _, session_id = _seed_collaborator_assignment(database_engine)
    with session_factory.begin() as session:
        session.get(TenantMembershipRecord, member).role = "PATRON_ADMIN"
        row = session.get(AuthSessionRecord, session_id)
        row.auth_strength = "MFA"
        row.mfa_verified_at = NOW
    resolver, tokens = _resolver(session_factory)
    return SimpleNamespace(
        tenant=tenant,
        identity=identity,
        member=member,
        session=session_id,
        resolver=resolver,
        token=tokens.issue(identity_id=identity, session_id=session_id, token_version=1),
    )


def test_context_resolves_under_real_owner_read_guard(session_factory, auth):
    @contextmanager
    def begin():
        with session_factory.begin() as session:
            session.execute(sa.text("SET LOCAL lock_timeout = '150ms'"))
            yield session

    resolver = replace(
        auth.resolver, session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin))
    )
    with session_factory.begin() as reader:
        _require_owner(
            reader,
            tenant_id=auth.tenant,
            membership_id=auth.member,
            identity_id=auth.identity,
            actor_kind="PATRON_ADMIN",
        )
        context = resolver.resolve(access_token=auth.token)
        assert context.actor_kind is ActorKind.PATRON_ADMIN
        assert context.membership_id == auth.member
        assert context.mfa_verified_at == NOW
        assert context.session_id == auth.session
    with session_factory() as session:
        row = session.get(AuthSessionRecord, auth.session)
        assert row.token_version == 1 and row.auth_strength == "MFA"


@pytest.mark.parametrize("state", ["SUSPENDED", "LOCKED", "ARCHIVED"])
def test_identity_state_remains_authoritative(session_factory, auth, state):
    with session_factory.begin() as session:
        session.get(IdentityRecord, auth.identity).lifecycle = state
    with pytest.raises(UnauthenticatedError, match="UNAUTHENTICATED"):
        auth.resolver.resolve(access_token=auth.token)


@pytest.mark.parametrize("code", ["40P01", "40001"])
def test_retry_rolls_back_and_rereads_security_state(session_factory, auth, code):
    attempts: list[int] = []

    @contextmanager
    def begin():
        attempts.append(len(attempts) + 1)
        if len(attempts) == 2:
            with session_factory.begin() as other:
                row = other.get(AuthSessionRecord, auth.session)
                row.state = "REVOKED"
                row.revoked_at = NOW
                row.revoke_reason = "SYNTHETIC_REVOKED_DURING_RETRY"
                row.token_version += 1
        with session_factory.begin() as session:
            yield session
            session.flush()
            if len(attempts) == 1:
                # Fixed test SQL only, never user input or an application setting.
                statement = {
                    "40P01": "DO $$BEGIN RAISE EXCEPTION 'test' USING ERRCODE='40P01';END$$",
                    "40001": "DO $$BEGIN RAISE EXCEPTION 'test' USING ERRCODE='40001';END$$",
                }[code]
                session.execute(sa.text(statement))

    resolver = replace(
        auth.resolver, session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin))
    )
    with pytest.raises(UnauthenticatedError):
        resolver.resolve(access_token=auth.token)
    assert attempts == [1, 2]
    with session_factory() as session:
        row = session.get(AuthSessionRecord, auth.session)
        assert row.state == "REVOKED" and row.token_version == 2
        assert row.mfa_verified_at == NOW


def test_authentication_retry_is_bounded(session_factory, auth):
    attempts = []

    @contextmanager
    def begin():
        attempts.append(1)
        with session_factory.begin() as session:
            session.execute(
                sa.text("DO $$BEGIN RAISE EXCEPTION 'test' USING ERRCODE='40P01';END$$")
            )
            yield session

    resolver = replace(
        auth.resolver, session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin))
    )
    with pytest.raises(sa.exc.OperationalError) as caught:
        resolver.resolve(access_token=auth.token)
    assert caught.value.orig.sqlstate == "40P01"
    assert len(attempts) == 2


def test_unrelated_database_error_is_not_retried(session_factory, auth):
    attempts = []

    @contextmanager
    def begin():
        attempts.append(1)
        with session_factory.begin() as session:
            session.execute(
                sa.text("DO $$BEGIN RAISE EXCEPTION 'test' USING ERRCODE='57014';END$$")
            )
            yield session

    resolver = replace(
        auth.resolver, session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin))
    )
    with pytest.raises(sa.exc.OperationalError) as caught:
        resolver.resolve(access_token=auth.token)
    assert caught.value.orig.sqlstate == "57014" and len(attempts) == 1


def test_successful_retry_uses_new_server_time_and_preserves_mfa(session_factory, auth):
    attempts = []

    class Clock:
        calls = 0

        def now(self):
            value = NOW + timedelta(seconds=self.calls)
            self.calls += 1
            return value

    @contextmanager
    def begin():
        attempts.append(1)
        with session_factory.begin() as session:
            yield session
            session.flush()
            if len(attempts) == 1:
                session.execute(
                    sa.text("DO $$BEGIN RAISE EXCEPTION 'test' USING ERRCODE='40P01';END$$")
                )

    clock = Clock()
    resolver = replace(
        auth.resolver,
        clock=clock,
        session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin)),
    )
    result = resolver.resolve(access_token=auth.token)
    assert len(attempts) == clock.calls == 2
    assert result.mfa_verified_at == NOW and result.authenticated_at == NOW
    with session_factory() as session:
        row = session.get(AuthSessionRecord, auth.session)
        assert row.last_seen_at == NOW + timedelta(seconds=1)
        assert row.expires_at == NOW + timedelta(hours=8, seconds=1)
        assert row.mfa_verified_at == NOW and row.token_version == 1


def _wait_blocked(factory, pid, blocker):
    import time

    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        with factory() as control:
            if control.scalar(
                sa.text("SELECT :blocker = ANY(pg_blocking_pids(:pid))"),
                {"blocker": blocker, "pid": pid},
            ):
                return
        time.sleep(0.01)
    pytest.fail("Expected native database lock was not observed")


@pytest.mark.parametrize("kind", ["identity", "membership"])
def test_pending_security_change_is_read_after_commit(session_factory, auth, kind):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    ready = Event()
    pids = []

    @contextmanager
    def begin():
        with session_factory.begin() as session:
            pids.append(session.scalar(sa.text("SELECT pg_backend_pid()")))
            ready.set()
            yield session

    resolver = replace(
        auth.resolver, session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=begin))
    )
    model, identifier = (
        (IdentityRecord, auth.identity)
        if kind == "identity"
        else (TenantMembershipRecord, auth.member)
    )
    with ThreadPoolExecutor(max_workers=1) as pool:
        with session_factory.begin() as writer:
            record = writer.scalar(sa.select(model).where(model.id == identifier).with_for_update())
            if kind == "identity":
                record.lifecycle = "SUSPENDED"
            else:
                record.state = "SUSPENDED"
            blocker = writer.scalar(sa.text("SELECT pg_backend_pid()"))
            future = pool.submit(resolver.resolve, access_token=auth.token)
            assert ready.wait(5)
            _wait_blocked(session_factory, pids[0], blocker)
            assert not future.done()
        with pytest.raises(UnauthenticatedError):
            future.result(timeout=5)


def test_native_suspension_waits_then_old_token_is_refused(database_engine, session_factory):
    from concurrent.futures import ThreadPoolExecutor
    from secrets import token_urlsafe
    from threading import Event

    from app.platform.security.authenticated_context import AuthenticationContextResolver
    from app.platform.security.authorization import AuthorizationPolicy
    from app.platform.security.membership_governance import MembershipGovernanceService
    from app.platform.security.tokens import JwtAccessTokenCodec

    from tests.security.test_membership_governance import NOW as gov_now
    from tests.security.test_membership_governance import _actor, _command, _seed

    tenant, owner, _, target = _seed(database_engine)
    with session_factory() as session:
        target_session = session.scalar(
            sa.select(AuthSessionRecord).where(
                AuthSessionRecord.tenant_id == tenant, AuthSessionRecord.membership_id == target
            )
        )
        session_id, identity_id = target_session.id, target_session.identity_id
    ready = Event()
    pids = []
    futures: list[Future] = []
    actor, command = _actor(tenant_id=tenant, membership_id=owner), _command(membership_id=target)

    @contextmanager
    def governance_begin():
        with session_factory.begin() as session:
            pids.append(session.scalar(sa.text("SELECT pg_backend_pid()")))
            ready.set()
            yield session

    service = MembershipGovernanceService(
        session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=governance_begin)),
        policy=AuthorizationPolicy(),
    )
    with ThreadPoolExecutor(max_workers=1) as pool:

        @contextmanager
        def resolver_begin():
            with session_factory.begin() as session:
                yield session
                if not futures:
                    blocker = session.scalar(sa.text("SELECT pg_backend_pid()"))
                    futures.append(
                        pool.submit(service.suspend, actor=actor, command=command, now=gov_now)
                    )
                    assert ready.wait(5)
                    _wait_blocked(session_factory, pids[0], blocker)

        clock = SimpleNamespace(now=lambda: gov_now)
        tokens = JwtAccessTokenCodec(
            signing_key=token_urlsafe(40), issuer="synthetic", audience="synthetic", clock=clock
        )
        resolver = AuthenticationContextResolver(
            session_factory=cast(sessionmaker[Session], SimpleNamespace(begin=resolver_begin)),
            access_tokens=tokens,
            clock=clock,
        )
        token = tokens.issue(identity_id=identity_id, session_id=session_id, token_version=1)
        assert resolver.resolve(access_token=token).membership_id == target
        result = futures[0].result(timeout=5)
        assert result.revoked_session_count == 1
        with pytest.raises(UnauthenticatedError):
            resolver.resolve(access_token=token)
    with session_factory() as session:
        row = session.get(AuthSessionRecord, session_id)
        assert row.state == "REVOKED" and row.token_version == 2
        assert row.mfa_verified_at == gov_now

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.application.commands import CreateCaseCommand
from app.modules.case.application.handlers import CreateCaseHandler
from app.modules.case.infrastructure.models.case import CaseConsultationLinkRecord, CaseRecord
from app.modules.case.infrastructure.repositories import SqlAlchemyCaseRepository
from app.modules.dce.application.commands import CreateConsultationCommand
from app.modules.dce.application.handlers import CreateConsultationHandler
from app.modules.dce.infrastructure.models.consultation import ConsultationRecord
from app.platform.events.dispatcher import CommandContext, CommandDispatcher, CommandExecutionError
from app.platform.persistence.models import TenantRecord

pytestmark = pytest.mark.db


def workflow(session_factory):
    from app.modules.case.application.commands import LinkCaseConsultationCommand
    from app.modules.case.application.link_consultation_handler import LinkCaseConsultationHandler

    tenant, actor, case, consultation = (uuid4() for _ in range(4))
    with session_factory.begin() as session:
        session.add(TenantRecord(id=tenant, slug="link-" + tenant.hex, lifecycle="ACTIVE"))
    context = CommandContext(
        tenant_id=str(tenant),
        actor_id=str(actor),
        actor_kind="PATRON_ADMIN",
        received_at=datetime.now(UTC),
    )
    dispatcher = CommandDispatcher(
        session_factory=session_factory,
        handlers={
            "CreateCase": CreateCaseHandler(SqlAlchemyCaseRepository),
            "CreateConsultation": CreateConsultationHandler(),
            "LinkCaseConsultation": LinkCaseConsultationHandler(),
        },
    )
    dispatcher.dispatch(
        command=CreateCaseCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            case_id=case,
            title="Affaire synthétique",
            object_description="Étude locale sans DCE applicable",
            scope_kind="SINGLE_LOT",
            lot_numbers=("1",),
            origin_kind="MANUAL",
            origin_rationale="Ouverture humaine de recette",
        ),
        context=context,
    )
    dispatcher.dispatch(
        command=CreateConsultationCommand(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            consultation_id=consultation,
            buyer_legal_name="Acheteur synthétique",
            object_label="Travaux de recette",
            source_channel="MANUAL_UPLOAD",
            source_reference="fixture locale déclarée",
            source_received_at=datetime.now(UTC),
        ),
        context=context,
    )
    command = LinkCaseConsultationCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        case_id=case,
        consultation_id=consultation,
        consultation_revision=0,
        expected_case_revision=0,
        reason="Rapprochement humain des références synthétiques, sans admission de pièce",
    )
    return dispatcher, context, command


def test_manual_case_gets_one_sourced_link_without_admitting_a_dce(session_factory):
    dispatcher, context, command = workflow(session_factory)
    first = dispatcher.dispatch(command=command, context=context)
    replay = dispatcher.dispatch(command=command, context=context)
    assert first.status == "SUCCEEDED" and replay.replayed
    with session_factory() as session:
        case = session.get(CaseRecord, command.case_id)
        assert case.consultation_id == command.consultation_id and case.aggregate_revision == 1
        assert case.applicable_dce_version_id is None and case.dce_freshness == "NO_DCE"
        links = session.scalars(
            sa.select(CaseConsultationLinkRecord).where(
                CaseConsultationLinkRecord.tenant_id == UUID(context.tenant_id),
                CaseConsultationLinkRecord.case_id == command.case_id,
            )
        ).all()
        assert len(links) == 1 and links[0].is_current
        assert links[0].rationale == command.reason
        assert links[0].scope_snapshot_json == case.scope_json


@pytest.mark.parametrize(
    "fault",
    ["case_revision", "consultation_revision", "foreign", "foreign_consultation", "archived"],
)
def test_stale_or_foreign_link_never_changes_case_or_history(session_factory, fault):
    dispatcher, context, command = workflow(session_factory)
    if fault == "case_revision":
        command = command.model_copy(update={"expected_case_revision": 99})
    elif fault == "consultation_revision":
        command = command.model_copy(update={"consultation_revision": 99})
    elif fault == "foreign":
        tenant = uuid4()
        with session_factory.begin() as session:
            session.add(TenantRecord(id=tenant, slug="foreign-" + tenant.hex, lifecycle="ACTIVE"))
        context = replace(context, tenant_id=str(tenant))
    elif fault == "foreign_consultation":
        tenant, foreign = uuid4(), uuid4()
        with session_factory.begin() as session:
            session.add(TenantRecord(id=tenant, slug="foreign-" + tenant.hex, lifecycle="ACTIVE"))
        dispatcher.dispatch(
            command=CreateConsultationCommand(
                command_id=uuid4(),
                idempotency_key=uuid4(),
                consultation_id=foreign,
                buyer_legal_name="Autre acheteur synthétique",
                object_label="Autre objet",
                source_channel="MANUAL_UPLOAD",
                source_received_at=datetime.now(UTC),
            ),
            context=replace(context, tenant_id=str(tenant)),
        )
        command = command.model_copy(update={"consultation_id": foreign})
    else:
        with session_factory.begin() as session:
            case = session.get(CaseRecord, command.case_id)
            case.lifecycle = "ARCHIVED"
            case.archived_reason = "Clôture synthétique de test"
            case.archived_at = datetime.now(UTC)
    with pytest.raises(CommandExecutionError):
        dispatcher.dispatch(command=command, context=context)
    with session_factory() as session:
        row = session.scalar(sa.select(CaseRecord).where(CaseRecord.id == command.case_id))
        assert row.consultation_id is None and row.aggregate_revision == 0
        assert (
            session.scalar(
                sa.select(sa.func.count())
                .select_from(CaseConsultationLinkRecord)
                .where(CaseConsultationLinkRecord.case_id == command.case_id)
            )
            == 0
        )


def test_a_new_command_cannot_replace_an_existing_consultation(session_factory):
    dispatcher, context, command = workflow(session_factory)
    dispatcher.dispatch(command=command, context=context)
    changed = command.model_copy(
        update={
            "command_id": uuid4(),
            "idempotency_key": uuid4(),
            "expected_case_revision": 1,
        }
    )
    with pytest.raises(CommandExecutionError):
        dispatcher.dispatch(command=changed, context=context)
    with session_factory() as session:
        assert (
            session.scalar(
                sa.select(sa.func.count())
                .select_from(CaseConsultationLinkRecord)
                .where(CaseConsultationLinkRecord.case_id == command.case_id)
            )
            == 1
        )
        assert session.get(ConsultationRecord, command.consultation_id)


def test_concurrent_link_intents_have_only_one_relationship(session_factory):
    from concurrent.futures import ThreadPoolExecutor

    dispatcher, context, command = workflow(session_factory)
    second = command.model_copy(update={"command_id": uuid4(), "idempotency_key": uuid4()})

    def dispatch(value):
        try:
            return dispatcher.dispatch(command=value, context=context).status
        except CommandExecutionError:
            return "REFUSED"

    with ThreadPoolExecutor(max_workers=2) as executor:
        states = list(executor.map(dispatch, [command, second]))
    assert states.count("SUCCEEDED") == states.count("REFUSED") == 1
    with session_factory() as session:
        assert session.get(CaseRecord, command.case_id).aggregate_revision == 1
        assert (
            session.scalar(
                sa.select(sa.func.count())
                .select_from(CaseConsultationLinkRecord)
                .where(CaseConsultationLinkRecord.case_id == command.case_id)
            )
            == 1
        )


def test_locked_consultation_is_refreshed_before_checking_its_revision(session_factory):
    from app.modules.case.application.link_consultation_handler import LinkCaseConsultationHandler

    _, context, command = workflow(session_factory)
    with session_factory.begin() as session:
        old = session.get(ConsultationRecord, command.consultation_id)
        assert old.aggregate_revision == 0
        with session_factory.begin() as other:
            other.get(ConsultationRecord, command.consultation_id).aggregate_revision = 1
        with pytest.raises(ValueError, match="CONSULTATION_REQUIRED_OR_STALE"):
            LinkCaseConsultationHandler().execute(session=session, command=command, context=context)


def http_client(session_factory):
    from types import SimpleNamespace
    from typing import Any, cast

    from app.bootstrap.application import AppRuntime
    from app.interfaces.http.routes.case_dce_applicability import (
        build_case_dce_applicability_router,
    )
    from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
    from app.platform.security.authorization import AuthorizationPolicy
    from app.platform.security.capabilities import capabilities_for
    from app.platform.security.context import ActorContext, ActorKind, MembershipState
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    dispatcher, context, command = workflow(session_factory)
    actor = ActorContext(
        actor_id=UUID(context.actor_id),
        identity_id=uuid4(),
        tenant_id=UUID(context.tenant_id),
        membership_id=uuid4(),
        actor_kind=ActorKind.PATRON_ADMIN,
        membership_state=MembershipState.ACTIVE,
        capabilities=capabilities_for(ActorKind.PATRON_ADMIN),
        assigned_case_ids=frozenset(),
        session_id=uuid4(),
        authenticated_at=datetime.now(UTC),
        mfa_verified_at=datetime.now(UTC),
        correlation_id=uuid4(),
    )
    current = {"actor": actor}
    runtime = SimpleNamespace(session_factory=session_factory, dispatcher=dispatcher)
    runtime.get_case_tenant_id = lambda **kw: AppRuntime.get_case_tenant_id(
        cast(Any, runtime), **kw
    )
    runtime.list_unlinked_consultations = lambda **kw: AppRuntime.list_unlinked_consultations(
        cast(Any, runtime), **kw
    )
    security = ConsultationSecurityRuntime(
        context_resolver=cast(Any, SimpleNamespace(resolve=lambda **kw: current["actor"])),
        policy=AuthorizationPolicy(),
    )
    app = FastAPI()
    app.include_router(
        build_case_dce_applicability_router(runtime=runtime, security_runtime=security)
    )
    return TestClient(app), current, command


def test_http_exposes_owned_unbound_choices_and_replays_the_exact_link(session_factory):
    client, _, command = http_client(session_factory)
    headers = {"Authorization": "Bearer fixture-token"}
    base = f"/api/v1/cases/{command.case_id}"
    options = client.get(base + "/consultation-options", headers=headers)
    assert options.status_code == 200, options.text
    assert options.json()["coverage"] == "PARTIAL"
    assert [item["id"] for item in options.json()["items"]] == [str(command.consultation_id)]
    assert options.headers["cache-control"] == "no-store"
    body = command.model_dump(mode="json", exclude={"case_id"})
    first = client.post(base + "/consultation", headers=headers, json=body)
    assert first.status_code == 201, first.text
    assert first.json()["result_code"] == "CASE_CONSULTATION_LINKED"
    replay = client.post(base + "/consultation", headers=headers, json=body)
    assert replay.status_code == 200 and replay.json()["replayed"]
    assert client.get(base + "/consultation-options", headers=headers).json()["items"] == []


@pytest.mark.parametrize(
    "fault,status", [("foreign", 404), ("collaborator", 403), ("suspended", 403)]
)
def test_http_never_exposes_choices_or_links_outside_authority(session_factory, fault, status):
    from app.platform.security.capabilities import capabilities_for
    from app.platform.security.context import ActorKind, MembershipState

    client, current, command = http_client(session_factory)
    actor = current["actor"]
    if fault == "foreign":
        actor = replace(actor, tenant_id=uuid4())
    elif fault == "collaborator":
        actor = replace(
            actor,
            actor_kind=ActorKind.COLLABORATEUR,
            capabilities=capabilities_for(ActorKind.COLLABORATEUR),
        )
    else:
        actor = replace(actor, membership_state=MembershipState.SUSPENDED)
    current["actor"] = actor
    headers = {"Authorization": "Bearer fixture-token"}
    base = f"/api/v1/cases/{command.case_id}"
    for response in (
        client.get(base + "/consultation-options", headers=headers),
        client.post(
            base + "/consultation",
            headers=headers,
            json=command.model_dump(mode="json", exclude={"case_id"}),
        ),
    ):
        assert response.status_code == status, response.text
        assert str(command.consultation_id) not in response.text


def test_another_actor_does_not_receive_the_creators_unbound_declarations(session_factory):
    client, current, command = http_client(session_factory)
    current["actor"] = replace(current["actor"], actor_id=uuid4())
    response = client.get(
        f"/api/v1/cases/{command.case_id}/consultation-options",
        headers={"Authorization": "Bearer fixture-token"},
    )
    assert response.status_code == 200
    assert response.json()["items"] == []

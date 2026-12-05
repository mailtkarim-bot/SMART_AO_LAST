"""Selected capacity references share the same read/write boundary as analysis sources."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.decision.infrastructure.capacity_reference import capacity_reference_is_current
from app.modules.optimization.infrastructure.dated_service import (
    DatedCapacityService,
    RecordDatedCapacityHandler,
)
from app.modules.patron_action.infrastructure.handover_reader import SqlAlchemyCaseHandoverReader
from app.platform.events.dispatcher import CommandDispatcher
from app.platform.security.authorization import AuthorizationPolicy
from tests.db.test_commitment_card_workflow import workflow as native_workflow
from tests.db.test_dated_capacity_workflow import command


@pytest.fixture
def capacity(session_factory, tmp_path):
    workflow = native_workflow.__wrapped__(session_factory, tmp_path)
    actor, case, now = workflow.actor, workflow.case, datetime.now(UTC)
    service = DatedCapacityService(
        session_factory=session_factory,
        dispatcher=CommandDispatcher(
            session_factory=session_factory,
            handlers={"RecordDatedCapacity": RecordDatedCapacityHandler()},
        ),
        policy=AuthorizationPolicy(),
    )
    cmd = command(service, actor, case, now)
    service.record(actor=actor, command=cmd, now=now)
    current = service.read(actor=actor, case_id=case, now=now)["current"]
    args = dict(
        tenant_id=actor.tenant_id,
        case_id=case,
        aggregate_id=cmd.run_id,
        aggregate_revision=1,
        content_hash=current["input_sha256"],
    )
    return service, actor, case, now, cmd, args


@pytest.mark.parametrize("second_reader", ["capacity", "contract_options"])
def test_two_readers_keep_selected_capacity_current(session_factory, capacity, second_reader):
    _, actor, case, _, _, args = capacity
    with session_factory.begin() as first:
        assert capacity_reference_is_current(first, **args)
        if second_reader == "capacity":
            with session_factory.begin() as second:
                assert capacity_reference_is_current(second, **args)
        else:
            result = SqlAlchemyCaseHandoverReader(session_factory).condition_options(
                tenant_id=actor.tenant_id, case_id=case
            )
            assert result["items"] == []


def test_capacity_read_keeps_writer_blocked_and_rejects_foreign_reference(
    session_factory, capacity
):
    *_, args = capacity
    with session_factory.begin() as reader:
        assert capacity_reference_is_current(reader, **args)
        with session_factory.begin() as writer:
            with pytest.raises(sa.exc.OperationalError) as caught, writer.begin_nested():
                writer.scalar(
                    sa.select(CaseRecord)
                    .where(CaseRecord.id == args["case_id"])
                    .with_for_update(nowait=True)
                )
            assert caught.value.orig.sqlstate == "55P03"
        assert not capacity_reference_is_current(reader, **dict(args, tenant_id=uuid4()))


def test_capacity_writer_still_refused_then_replacement_invalidates_old_run(
    session_factory, capacity
):
    service, actor, case, now, cmd, args = capacity
    with session_factory.begin() as writer:
        writer.scalar(sa.select(CaseRecord).where(CaseRecord.id == case).with_for_update())
        with session_factory.begin() as reader:
            assert not capacity_reference_is_current(reader, **args)
    with session_factory.begin() as reader:
        assert capacity_reference_is_current(reader, **args)
    service.record(
        actor=actor,
        command=cmd.model_copy(
            update={
                "command_id": uuid4(),
                "idempotency_key": uuid4(),
                "run_id": uuid4(),
                "expected_revision": 1,
            }
        ),
        now=now,
    )
    with session_factory.begin() as reader:
        assert not capacity_reference_is_current(reader, **args)

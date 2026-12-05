"""Contract freshness is read concurrently by changes and closure, not a human approval."""

import pytest
import sqlalchemy as sa
from app.modules.pricing.infrastructure.case_closure_reader import SqlAlchemyCaseClosureReader
from app.modules.pricing.infrastructure.models.contract_instrument_version import (
    ContractInstrumentVersionRecord,
)
from app.modules.pricing.infrastructure.operational_change_sources import (
    context_state,
    declared_contract,
)
from app.platform.events.dispatcher import CommandExecutionError
from tests.db.test_operational_change_workflow import (
    test_change_follows_the_exact_handover_and_safe_published_action as populate,
)
from tests.db.test_operational_change_workflow import workflow as native_workflow


@pytest.fixture
def change(session_factory, tmp_path):
    w = native_workflow.__wrapped__(session_factory, tmp_path)
    populate(session_factory, w)
    rows = w.service._reader.list_for_case(tenant_id=w.d.patron.tenant_id, case_id=w.d.case)
    return w, rows[0]["current_operational_context"]


@pytest.mark.parametrize("second_reader", ["context", "changes", "closure"])
def test_change_and_closure_reads_share_exact_contract(session_factory, change, second_reader):
    w, captured = change
    args = dict(tenant_id=w.d.patron.tenant_id, case_id=w.d.case)
    with session_factory.begin() as first:
        assert (
            context_state(first, **args, context=captured, storage=w.d.service._storage)[0]
            == "CURRENT"
        )
        if second_reader == "context":
            with session_factory.begin() as second:
                assert (
                    context_state(second, **args, context=captured, storage=w.d.service._storage)[0]
                    == "CURRENT"
                )
        elif second_reader == "changes":
            assert w.service._reader.list_for_case(**args)[0]["source_state"] == "CURRENT"
        else:
            result = SqlAlchemyCaseClosureReader(session_factory).read(**args)
            assert len(result["change_actions"]) == 1
            assert result["change_actions"][0]["context_state"] != "REVIEW_REQUIRED"


def test_active_contract_writer_refuses_read_without_aborting_reader(session_factory, change):
    w, captured = change
    args = dict(tenant_id=w.d.patron.tenant_id, case_id=w.d.case)
    with session_factory.begin() as writer:
        writer.scalar(
            sa.select(ContractInstrumentVersionRecord)
            .where(ContractInstrumentVersionRecord.id == w.d.instrument)
            .with_for_update()
        )
        with session_factory.begin() as reader:
            state, reasons = context_state(
                reader, **args, context=captured, storage=w.d.service._storage
            )
            assert state == "REVIEW_REQUIRED"
            assert "DECLARED_CONTRACT_REVIEW_REQUIRED" in reasons
            assert reader.scalar(sa.select(sa.literal(1))) == 1
    assert w.service._reader.list_for_case(**args)[0]["source_state"] == "CURRENT"


def test_contract_write_lookup_keeps_exclusive_default(session_factory, change):
    w, captured = change
    args = dict(tenant_id=w.d.patron.tenant_id, case_id=w.d.case)
    with session_factory.begin() as reader:
        assert (
            context_state(reader, **args, context=captured, storage=w.d.service._storage)[0]
            == "CURRENT"
        )
        with session_factory.begin() as writer:
            with pytest.raises(CommandExecutionError, match="SOURCE_CONFLICT"):
                declared_contract(writer, **args, instrument_id=w.d.instrument)
            assert writer.scalar(sa.select(sa.literal(1))) == 1
    with session_factory.begin() as writer:
        assert declared_contract(writer, **args, instrument_id=w.d.instrument)[
            "declared_contract_id"
        ] == str(w.d.instrument)


def test_native_supersession_waits_for_reader_then_invalidates_old_context(session_factory, change):
    from datetime import UTC, datetime
    from uuid import uuid4

    from app.modules.pricing.application.contract_execution_evidence_commands import (
        DeclareContractInstrumentSupersessionCommand,
    )
    from app.modules.pricing.application.contract_instrument_supersession_handler import (
        DeclareContractInstrumentSupersessionHandler,
    )
    from app.modules.pricing.infrastructure.models.contract_instrument_supersession import (
        ContractInstrumentSupersessionRecord,
    )
    from app.platform.events.dispatcher import CommandContext
    from tests.db.test_candidate_retrieval_sql import _clone

    w, captured = change
    args = dict(tenant_id=w.d.patron.tenant_id, case_id=w.d.case)
    replacement = uuid4()
    with session_factory.begin() as session:
        old = session.get(ContractInstrumentVersionRecord, w.d.instrument)
        session.add(
            _clone(
                old, id=replacement, version_reference="SCENARIO-v2", instrument_kind="AMENDMENT"
            )
        )
    command = DeclareContractInstrumentSupersessionCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        supersession_id=uuid4(),
        case_id=w.d.case,
        replacing_contract_instrument_version_id=replacement,
        replaced_contract_instrument_version_id=w.d.instrument,
        rationale="Remplacement de source synthétique, sans effet juridique.",
    )
    actor = CommandContext(
        tenant_id=w.d.patron.tenant_id,
        case_id=w.d.case,
        actor_id=w.d.patron.actor_id,
        actor_kind="PATRON_ADMIN",
        membership_id=w.d.patron.membership_id,
        received_at=datetime.now(UTC),
    )
    handler = DeclareContractInstrumentSupersessionHandler()
    with session_factory.begin() as reader:
        assert (
            context_state(reader, **args, context=captured, storage=w.d.service._storage)[0]
            == "CURRENT"
        )
        with session_factory.begin() as writer:
            writer.execute(sa.text("SET LOCAL lock_timeout = '100ms'"))
            with pytest.raises(sa.exc.OperationalError) as caught, writer.begin_nested():
                handler.execute(session=writer, command=command, context=actor)
                writer.flush()
            assert caught.value.orig.sqlstate == "55P03"
            assert (
                writer.scalar(
                    sa.select(sa.func.count()).select_from(ContractInstrumentSupersessionRecord)
                )
                == 0
            )
    with session_factory.begin() as writer:
        result = handler.execute(session=writer, command=command, context=actor)
        assert result.result_code == "CONTRACT_INSTRUMENT_SUPERSESSION_DECLARED"
    with session_factory.begin() as reader:
        assert (
            context_state(reader, **args, context=captured, storage=w.d.service._storage)[0]
            == "REVIEW_REQUIRED"
        )

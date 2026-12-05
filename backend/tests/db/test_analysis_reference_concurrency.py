"""Real source locks: readers coexist, writers and obsolete contexts still fail closed."""

from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.decision.infrastructure.analysis_reference import assessment_reference_is_current
from app.modules.decision.infrastructure.models.risk import DecisionRiskRecord
from app.modules.patron_action.infrastructure.handover_reader import SqlAlchemyCaseHandoverReader
from tests.db.test_analysis_assessment_sql import record_setup
from tests.db.test_candidate_retrieval_sql import _clone
from tests.db.test_case_analysis_summary_sql import dossier as source_dossier


@pytest.fixture
def assessment(session_factory):
    dossier = source_dossier.__wrapped__(session_factory)
    seed, command, dispatcher, actor = record_setup(session_factory, dossier)
    dispatcher.dispatch(command=command, context=actor)
    return seed, command


def reference(assessment):
    seed, command = assessment
    return dict(
        tenant_id=seed[0],
        case_id=seed[1],
        aggregate_id=command.assessment_id,
        aggregate_revision=1,
        content_hash=command.source_context_sha256,
    )


@pytest.mark.parametrize("second_reader", ["assessment", "contract_options"])
def test_two_readers_keep_same_exact_assessment_current(session_factory, assessment, second_reader):
    args = reference(assessment)
    with session_factory.begin() as first:
        assert assessment_reference_is_current(first, **args)
        if second_reader == "assessment":
            with session_factory.begin() as second:
                assert assessment_reference_is_current(second, **args)
        else:
            result = SqlAlchemyCaseHandoverReader(session_factory).condition_options(
                tenant_id=args["tenant_id"], case_id=args["case_id"]
            )
            assert result["items"] == []
            assert len(result["source_context_sha256"]) == 64
        assert assessment_reference_is_current(first, **args)


def source(assessment, kind):
    seed, command = assessment
    return {
        "case": (CaseRecord, seed[1]),
        "risk": (DecisionRiskRecord, command.point_id),
        "document": (DceDocumentRecord, seed[3]),
        "version": (DceVersionRecord, seed[2]),
    }[kind]


@pytest.mark.parametrize("kind", ["case", "risk", "document", "version"])
def test_locked_source_writer_remains_unavailable(session_factory, assessment, kind):
    args = reference(assessment)
    model, identifier = source(assessment, kind)
    with session_factory.begin() as writer:
        writer.scalar(sa.select(model).where(model.id == identifier).with_for_update())
        with session_factory.begin() as reader:
            assert not assessment_reference_is_current(reader, **args)
            assert reader.scalar(sa.select(sa.literal(1))) == 1
    with session_factory.begin() as reader:
        assert assessment_reference_is_current(reader, **args)


@pytest.mark.parametrize("kind", ["case", "risk", "document", "version"])
def test_verified_reader_keeps_source_writer_blocked(session_factory, assessment, kind):
    model, identifier = source(assessment, kind)
    with session_factory.begin() as reader:
        assert assessment_reference_is_current(reader, **reference(assessment))
        with session_factory.begin() as writer:
            with pytest.raises(sa.exc.OperationalError) as caught, writer.begin_nested():
                writer.scalar(
                    sa.select(model).where(model.id == identifier).with_for_update(nowait=True)
                )
            assert caught.value.orig.sqlstate == "55P03"


def test_source_replacement_refuses_old_assessment_after_transaction(session_factory, assessment):
    seed, _ = assessment
    args = reference(assessment)
    with session_factory() as reader:
        assert assessment_reference_is_current(reader, **args)
        reader.commit()
        with session_factory.begin() as writer:
            old = writer.get(DceVersionRecord, seed[2])
            successor = uuid4()
            writer.add(_clone(old, id=successor, corpus_hash="e" * 64))
            writer.flush()
            case = writer.get(CaseRecord, seed[1])
            case.applicable_dce_version_id = successor
        assert not assessment_reference_is_current(reader, **args)


def test_source_cache_does_not_cross_scope_or_flush(session_factory, assessment):
    args = reference(assessment)
    with session_factory.begin() as reader:
        assert assessment_reference_is_current(reader, **args)
        for field, invalid in [
            ("tenant_id", uuid4()),
            ("case_id", uuid4()),
            ("aggregate_id", uuid4()),
            ("aggregate_revision", 2),
            ("content_hash", "f" * 64),
        ]:
            assert not assessment_reference_is_current(reader, **dict(args, **{field: invalid}))
        case = reader.get(CaseRecord, args["case_id"])
        case.dce_freshness = "REVIEW_REQUIRED"
        assert not assessment_reference_is_current(reader, **args)


@pytest.mark.parametrize("writer_first", [False, True])
def test_requirement_source_preserves_reader_writer_exclusion(
    session_factory, tmp_path, writer_first
):
    from app.modules.dce.infrastructure.models.dce_requirements import DceRequirementRecord
    from tests.db.test_commitment_card_workflow import workflow as native_workflow

    workflow = native_workflow.__wrapped__(session_factory, tmp_path)
    command = workflow.assessment
    args = dict(
        tenant_id=workflow.actor.tenant_id,
        case_id=workflow.case,
        aggregate_id=command.assessment_id,
        aggregate_revision=1,
        content_hash=command.source_context_sha256,
    )
    query = sa.select(DceRequirementRecord).where(DceRequirementRecord.id == command.point_id)
    with session_factory.begin() as first:
        if writer_first:
            first.scalar(query.with_for_update())
            with session_factory.begin() as reader:
                assert not assessment_reference_is_current(reader, **args)
        else:
            assert assessment_reference_is_current(first, **args)
            with session_factory.begin() as writer:
                with pytest.raises(sa.exc.OperationalError) as caught, writer.begin_nested():
                    writer.scalar(query.with_for_update(nowait=True))
                assert caught.value.orig.sqlstate == "55P03"
    with session_factory.begin() as reader:
        assert assessment_reference_is_current(reader, **args)


@pytest.mark.parametrize("kind", ["risk", "risk_requirement"])
def test_prospective_risk_writer_waits_for_verified_source_reader(
    session_factory, assessment, kind
):
    from app.modules.decision.infrastructure.risk_repository import SqlAlchemyDecisionRiskRepository
    from app.modules.decision.infrastructure.risk_requirement_repository import (
        SqlAlchemyDecisionRiskRequirementLinkRepository,
    )

    seed, _ = assessment
    repository = (
        SqlAlchemyDecisionRiskRepository()
        if kind == "risk"
        else SqlAlchemyDecisionRiskRequirementLinkRepository()
    )
    with session_factory.begin() as reader:
        assert assessment_reference_is_current(reader, **reference(assessment))
        with session_factory.begin() as writer:
            writer.execute(sa.text("SET LOCAL lock_timeout = '100ms'"))
            with pytest.raises(sa.exc.OperationalError) as caught, writer.begin_nested():
                repository.case_uses_dce_version(
                    session=writer, tenant_id=seed[0], case_id=seed[1], dce_version_id=seed[2]
                )
            assert caught.value.orig.sqlstate == "55P03"
    with session_factory.begin() as writer:
        assert repository.case_uses_dce_version(
            session=writer, tenant_id=seed[0], case_id=seed[1], dce_version_id=seed[2]
        )

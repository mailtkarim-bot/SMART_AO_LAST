from dataclasses import replace
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.preparation.application.commands import EvaluatePreparationReadinessCommand
from app.platform.security.context import ActorKind
from app.platform.security.models import (
    CaseAssignmentRecord,
    PreparationPackageRecord,
    PreparationReadinessRecord,
)

from tests.application.test_collab_work_task import NOW, _seed
from tests.application.test_preparation_completeness import _enable_preparation_scope

pytest_plugins = ("tests.application.test_preparation_completeness",)


def opening(session_factory, service):
    actor, assignment, case, _ = _seed(session_factory)
    actor = _enable_preparation_scope(session_factory, actor, assignment)
    return actor, assignment, case, service.read_entry(actor=actor, case_id=case, now=NOW)


def test_opening_only_reads_owned_sources_and_proposes_a_stable_package(
    session_factory, preparation_service
):
    actor, assignment, case, entry = opening(session_factory, preparation_service)
    assert entry["case_id"] == case and entry["assignment_id"] == assignment
    assert entry["can_start"] and not entry["package_exists"]
    assert (
        entry["package_id"]
        == preparation_service.read_entry(actor=actor, case_id=case, now=NOW)["package_id"]
    )
    assert entry["package_revision"] == 0 and entry["package_state"] is None
    assert "storage_key" not in entry and "tenant_id" not in entry
    with session_factory() as session:
        assert not list(
            session.scalars(
                sa.select(PreparationPackageRecord).where(
                    PreparationPackageRecord.tenant_id == actor.tenant_id
                )
            )
        )
        assert not list(
            session.scalars(
                sa.select(PreparationReadinessRecord).where(
                    PreparationReadinessRecord.tenant_id == actor.tenant_id
                )
            )
        )


def test_first_native_evaluation_creates_the_package_with_visible_blockers_and_reopens_it(
    session_factory, preparation_service
):
    actor, assignment, case, entry = opening(session_factory, preparation_service)
    package_id = UUID(str(entry["package_id"]))
    command = EvaluatePreparationReadinessCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        package_id=package_id,
        case_id=case,
        assignment_id=assignment,
        dce_version_id=UUID(str(entry["dce_version_id"])),
        expected_revision=0,
    )
    result = preparation_service.execute(actor=actor, command=command, now=NOW)
    assert result.result_code == "PREPARATION_READINESS_EVALUATED"
    reread = preparation_service.read_entry(actor=actor, case_id=case, now=NOW)
    assert (
        reread["package_exists"]
        and reread["package_id"] == package_id
        and reread["package_revision"] == 1
    )
    assert reread["package_state"] == "BLOCKED"
    replay = preparation_service.execute(actor=actor, command=command, now=NOW)
    assert replay.replayed
    with session_factory() as session:
        assert (
            len(
                list(
                    session.scalars(
                        sa.select(PreparationPackageRecord).where(
                            PreparationPackageRecord.tenant_id == actor.tenant_id
                        )
                    )
                )
            )
            == 1
        )
        assert (
            len(
                list(
                    session.scalars(
                        sa.select(PreparationReadinessRecord).where(
                            PreparationReadinessRecord.tenant_id == actor.tenant_id
                        )
                    )
                )
            )
            == 1
        )


@pytest.mark.parametrize("fault", ["tenant", "member", "patron", "suspended", "expired"])
def test_opening_never_discloses_a_case_outside_the_active_owned_assignment(
    session_factory, preparation_service, fault
):
    actor, assignment, case, _ = opening(session_factory, preparation_service)
    if fault == "tenant":
        actor = replace(actor, tenant_id=uuid4())
    elif fault == "member":
        actor = replace(actor, membership_id=uuid4())
    elif fault == "patron":
        actor = replace(actor, actor_kind=ActorKind.PATRON_ADMIN)
    else:
        with session_factory.begin() as session:
            row = session.get(CaseAssignmentRecord, assignment)
            assert row is not None
            if fault == "suspended":
                row.state = "SUSPENDED"
            else:
                from datetime import timedelta

                row.starts_at = NOW - timedelta(days=2)
                row.ends_at = NOW - timedelta(days=1)
    with pytest.raises(PermissionError):
        preparation_service.read_entry(actor=actor, case_id=case, now=NOW)


def test_opening_does_not_present_a_replaced_source_as_a_current_preparation(
    session_factory, preparation_service
):
    actor, _, case, _ = opening(session_factory, preparation_service)
    with session_factory.begin() as session:
        record = session.get(CaseRecord, case)
        assert record is not None
        record.dce_freshness = "REVIEW_REQUIRED"
    entry = preparation_service.read_entry(actor=actor, case_id=case, now=NOW)
    assert (
        not entry["can_start"]
        and entry["package_id"] is None
        and "DCE_REVIEW_REQUIRED" in entry["issues"]
    )

import os

import pytest
import sqlalchemy as sa
from app.platform.persistence.models import TenantRecord
from app.platform.security.bootstrap import TenantBootstrapService
from app.platform.security.models import (
    IdentityRecord,
    TenantMembershipRecord,
    TenantOwnerRecord,
    TotpFactorRecord,
)
from tests.ops.test_local_acceptance import recipe

pytestmark = pytest.mark.db


@pytest.fixture
def native_recipe(database_engine, monkeypatch):
    # The CLI's recipe-only DSN guard is tested separately; exercise transactions
    # on this explicitly disposable engine without authorizing any other target.
    assert os.environ.get("SMART_AO_TEST_DISPOSABLE_DATABASE") == "1"
    module = recipe()
    expected = database_engine.url.render_as_string(hide_password=False)

    def require_disposable_target(url):
        if url != expected:
            raise ValueError("TEST_DATABASE_TARGET_MISMATCH")

    monkeypatch.setattr(module, "validate_database", require_disposable_target)
    return module


@pytest.fixture(autouse=True)
def isolated_security_records(session_factory):
    with session_factory.begin() as session:
        session.execute(sa.text("TRUNCATE TABLE tenants, identities CASCADE"))


def test_native_bootstrap_repeats_without_another_owner_or_mfa_act(
    database_engine, session_factory, tmp_path, native_recipe
):
    module = native_recipe
    profile = module.prepare_profile(tmp_path / "profile")
    first = module.initialize_patron(database_engine, profile)
    assert module.initialize_patron(database_engine, profile) == first
    with session_factory() as session:
        for model in (TenantRecord, IdentityRecord, TenantMembershipRecord, TenantOwnerRecord):
            assert session.scalar(sa.select(sa.func.count()).select_from(model)) == 1
        assert session.scalar(sa.select(sa.func.count()).select_from(TotpFactorRecord)) == 0


def test_interrupted_completion_rolls_back_provisioning(
    database_engine, session_factory, tmp_path, monkeypatch, native_recipe
):
    module = native_recipe
    profile = module.prepare_profile(tmp_path / "profile")

    def unavailable(*args, **kwargs):
        raise RuntimeError("synthetic interruption")

    monkeypatch.setattr(TenantBootstrapService, "complete_first_patron", unavailable)
    with pytest.raises(RuntimeError, match="synthetic interruption"):
        module.initialize_patron(database_engine, profile)
    with session_factory() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(TenantRecord)) == 0
        assert session.scalar(sa.select(sa.func.count()).select_from(IdentityRecord)) == 0


def test_foreign_profile_cannot_reuse_or_replace_the_owner(
    database_engine, session_factory, tmp_path, native_recipe
):
    module = native_recipe
    first = module.prepare_profile(tmp_path / "first")
    tenant = module.initialize_patron(database_engine, first)
    foreign = module.prepare_profile(tmp_path / "foreign")
    with pytest.raises(ValueError, match="FOREIGN_RECIPE_STATE"):
        module.initialize_patron(database_engine, foreign)
    assert module.initialize_patron(database_engine, first) == tenant
    with session_factory() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(TenantOwnerRecord)) == 1


def test_restart_does_not_reactivate_a_suspended_patron(
    database_engine, session_factory, tmp_path, native_recipe
):
    module = native_recipe
    profile = module.prepare_profile(tmp_path / "profile")
    module.initialize_patron(database_engine, profile)
    with session_factory.begin() as session:
        membership = session.scalar(sa.select(TenantMembershipRecord))
        membership.state = "SUSPENDED"
    with pytest.raises(ValueError, match="PATRON_PROFILE_REVIEW_REQUIRED"):
        module.initialize_patron(database_engine, profile)
    with session_factory() as session:
        assert session.scalar(sa.select(TenantMembershipRecord.state)) == "SUSPENDED"

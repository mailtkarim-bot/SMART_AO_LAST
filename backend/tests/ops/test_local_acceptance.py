import importlib.util
import json
import os
import secrets
from pathlib import Path

import pytest
from cryptography.fernet import Fernet


def recipe():
    path = Path(__file__).parents[3] / "scripts/local_acceptance.py"
    spec = importlib.util.spec_from_file_location("local_acceptance", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_private_profile_is_stable_and_does_not_seed_an_agreement(tmp_path):
    module = recipe()
    state = tmp_path / "recette"
    first = module.prepare_profile(state)
    second = module.prepare_profile(state)
    assert first["recipe_id"] == second["recipe_id"]
    assert secrets.compare_digest(first["password"], second["password"])
    assert (state.stat().st_mode & 0o777) == 0o700
    assert ((state / "profile.json").stat().st_mode & 0o777) == 0o600
    assert first["kind"] == "LOCAL_SYNTHETIC_R1"
    assert "mfa_verified_at" not in first and "tenant_id" not in first
    Fernet(first["totp_key"])


@pytest.mark.parametrize("fault", ["permissions", "profile", "symlink"])
def test_resume_refuses_an_untrusted_profile(tmp_path, fault):
    module = recipe()
    state = tmp_path / "recette"
    module.prepare_profile(state)
    path = state / "profile.json"
    if fault == "permissions":
        path.chmod(0o644)
    elif fault == "profile":
        data = json.loads(path.read_text())
        data["kind"] = "PRODUCTION"
        path.write_text(json.dumps(data))
    else:
        path.rename(state / "saved.json")
        path.symlink_to(state / "saved.json")
    with pytest.raises(ValueError):
        module.prepare_profile(state)


def test_compose_environment_cannot_inherit_a_business_endpoint(monkeypatch):
    monkeypatch.setenv("SMART_AO_DATABASE_URL", "foreign-database")
    monkeypatch.setenv("POSTGRES_DB", "foreign-database")
    monkeypatch.setenv("COMPOSE_PROJECT_NAME", "foreign-project")
    monkeypatch.setenv("DOCKER_CONTEXT", "foreign-context")
    clean = recipe().compose_environment()
    assert not any(key.startswith(("SMART_AO_", "POSTGRES_", "COMPOSE_")) for key in clean)
    assert "DOCKER_CONTEXT" not in clean and "PATH" in clean


@pytest.mark.parametrize("endpoint", ["ssh://server", "tcp://127.0.0.1:2375", "https://server"])
def test_recipe_refuses_remote_docker(endpoint):
    with pytest.raises(ValueError):
        recipe().validate_docker_endpoint(endpoint)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://smartao_recette@remote/smartao_recette_r1",
        "postgresql+psycopg://smartao_recette@127.0.0.1/real_business",
        "postgresql+psycopg://operator@127.0.0.1/smartao_recette_r1",
    ],
)
def test_bootstrap_refuses_a_foreign_database(url):
    with pytest.raises(ValueError):
        recipe().validate_database(url)


def test_receipt_is_private_and_contains_only_login_material(tmp_path):
    module = recipe()
    profile = module.prepare_profile(tmp_path / "recette")
    path = module.write_credentials(tmp_path / "recette", profile, "tenant-fixture")
    data = json.loads(path.read_text())
    assert set(data) == {"url", "tenant_id", "email", "password"}
    assert data["tenant_id"] == "tenant-fixture"
    assert (path.stat().st_mode & 0o777) == 0o600
    assert os.stat(path).st_uid == os.getuid()


def test_private_environment_writer_preserves_text_without_json_encoding(tmp_path):
    path = tmp_path / "compose.env"
    recipe().write_private(path, "SYNTHETIC=1\n")
    assert path.read_text() == "SYNTHETIC=1\n"
    assert (path.stat().st_mode & 0o777) == 0o600

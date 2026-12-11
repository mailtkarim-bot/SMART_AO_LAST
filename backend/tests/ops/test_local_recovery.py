"""A recovery bundle is private, exact, bounded and never restores over a live DB."""

import importlib.util
import json
import sys
from hashlib import sha256
from pathlib import Path

import pytest


def recovery():
    path = Path(__file__).parents[3] / "scripts/local_recovery.py"
    assert path.exists(), "Local recovery command is missing"
    spec = importlib.util.spec_from_file_location("local_recovery", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def bundle(tmp_path):
    root = tmp_path / "bundle"
    root.mkdir(mode=0o700)
    files = {}
    for name in ("database.dump", "quarantine.tar.gz", "profile.json"):
        p = root / name
        p.write_bytes(b"fixture")
        p.chmod(0o600)
        files[name] = sha256(p.read_bytes()).hexdigest()
    m = root / "manifest.json"
    m.write_text(json.dumps({"kind": "SMART_AO_LOCAL_RECOVERY_V1", "files": files}))
    m.chmod(0o600)
    return root


def test_verify_accepts_exact_private_bundle(tmp_path):
    root = bundle(tmp_path)
    assert recovery().verify_bundle(root)["kind"] == "SMART_AO_LOCAL_RECOVERY_V1"


@pytest.mark.parametrize(
    "fault", ["changed", "symlink", "permissions", "missing", "escape", "extra"]
)
def test_verify_refuses_incomplete_changed_or_unsafe_bundle(tmp_path, fault):
    root = bundle(tmp_path)
    p = root / "database.dump"
    if fault == "changed":
        p.write_bytes(b"modified")
    elif fault == "symlink":
        p.unlink()
        p.symlink_to(root / "profile.json")
    elif fault == "permissions":
        p.chmod(0o644)
    elif fault == "missing":
        p.unlink()
    else:
        m = root / "manifest.json"
        data = json.loads(m.read_text())
        data["files"]["../foreign" if fault == "escape" else "unplanned"] = "a" * 64
        m.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        recovery().verify_bundle(root)


def test_restore_target_never_reuses_a_recipe_or_test_database():
    m = recovery()
    for name in ("smartao-r1-existing", "smartao-r1-tests", "postgres", "remote/name"):
        with pytest.raises(ValueError):
            m.validate_restore_name(name)
    m.validate_restore_name("smartao-restore-" + "a" * 32)


def test_failed_backup_restarts_exact_existing_writers_without_compose_dependencies(
    tmp_path, monkeypatch
):
    m = recovery()
    m.STATE = tmp_path / "state"
    sys.modules["local_acceptance"].prepare_profile(m.STATE)
    monkeypatch.setattr(m, "docker_context", lambda: (["docker"], {}))
    monkeypatch.setattr(m, "require_owned_resources", lambda *args: None)
    containers = [
        {"Service": name, "State": "running", "ID": name + "-existing"}
        for name in ("postgres", "backend", "dce-processing-worker", "dce-retention-worker")
    ]

    def output(command, **kwargs):
        if "ps" in command:
            return "\n".join(json.dumps(row) for row in containers)
        if "{{.Image}}" in command:
            return "sha256:" + "a" * 64
        return "owned-quarantine"

    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if "pg_dump" in command:
            raise RuntimeError("fixture backup failure")

    monkeypatch.setattr(m, "output", output)
    monkeypatch.setattr(m, "run", run)
    with pytest.raises(RuntimeError, match="fixture backup failure"):
        m.backup()
    assert calls[-1] == [
        "docker",
        "start",
        "backend-existing",
        "dce-processing-worker-existing",
        "dce-retention-worker-existing",
    ]


def test_database_probe_never_pulls_an_image(tmp_path, monkeypatch):
    m = recovery()
    calls = []

    def output(command, **kwargs):
        calls.append(command)
        return "{}"

    monkeypatch.setattr(m, "output", output)
    m.database_state(["docker"], {}, "isolated-container", "sha256:" + "a" * 64, tmp_path)
    assert "--pull=never" in calls[0]


def test_named_recovery_rejects_a_path_escape_before_docker():
    import subprocess

    path = Path(__file__).parents[3] / "scripts/local_recovery.py"
    result = subprocess.run(
        [sys.executable, str(path), "--instance", "../foreign", "verify", "unused"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode != 0
    assert "INVALID_INSTALLATION_NAME" in result.stderr

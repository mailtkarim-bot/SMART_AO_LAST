"""Private local snapshots and an isolated restore exercise, never an in-place restore."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from local_acceptance import (
    ROOT,
    compose_environment,
    installation_options,
    private_directory,
    read_profile,
    require_owned_resources,
    validate_docker_endpoint,
)

FILES = {"database.dump", "quarantine.tar.gz", "profile.json"}
STATE = ROOT / ".local-proofs/recette-r1"
KIND = "SMART_AO_LOCAL_RECOVERY_V1"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_bundle(directory):
    if directory.is_symlink() or directory.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_BUNDLE_REQUIRED")
    manifest = directory / "manifest.json"
    if (
        manifest.is_symlink()
        or manifest.stat().st_mode & 0o077
        or manifest.stat().st_size > 1000000
    ):
        raise ValueError("PRIVATE_MANIFEST_REQUIRED")
    data = json.loads(manifest.read_text())
    if data.get("kind") != KIND or set(data.get("files", {})) != FILES:
        raise ValueError("INVALID_RECOVERY_MANIFEST")
    for name in FILES:
        path = directory / name
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_mode & 0o077
            or not re.fullmatch(r"[a-f0-9]{64}", data["files"][name])
            or digest(path) != data["files"][name]
        ):
            raise ValueError("RECOVERY_INTEGRITY_FAILED")
    return data


def validate_restore_name(name):
    if not re.fullmatch(r"smartao-restore-[a-f0-9]{32}", name):
        raise ValueError("ISOLATED_RESTORE_REQUIRED")


def run(args, **kwargs):
    return subprocess.run(args, check=True, timeout=600, **kwargs)


def output(args, **kwargs):
    return run(args, stdout=subprocess.PIPE, **kwargs).stdout.decode().strip()


def docker_context():
    env = compose_environment()
    endpoint = os.getenv("DOCKER_HOST") or output(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], env=env
    )
    return ["docker", "--host", validate_docker_endpoint(endpoint)], env


# Hash every persisted row without printing its content, including encrypted MFA and history.
DATABASE_STATE = r"""
import hashlib, json
import sqlalchemy as sa
from pathlib import Path
p=json.loads(Path('/bundle/profile.json').read_text())
url=sa.URL.create('postgresql+psycopg',username='smartao_recette',password=p['db_password'],host='127.0.0.1',database='smartao_recette_r1')
e=sa.create_engine(url)
result={}
objects={}
with e.connect().execution_options(isolation_level='REPEATABLE READ') as c:
 c.execute(sa.text('SET TRANSACTION READ ONLY'))
 for name in sorted(sa.inspect(c).get_table_names(schema='public')):
  quoted=c.dialect.identifier_preparer.quote(name)
  h=hashlib.sha256(); count=0
  for row in c.execute(sa.text(f'SELECT to_jsonb(t)::text FROM public.{quoted} t ORDER BY 1')):
   raw=row[0].encode(); h.update(len(raw).to_bytes(8,'big')); h.update(raw); count+=1
  result[name]={'count':count,'sha256':h.hexdigest()}
 for query in (
  "SELECT storage_key,sha256 FROM dce_staged_objects "
  "WHERE state='CONSUMED' AND scan_verdict='CLEAN'",
  "SELECT storage_key,content_sha256 FROM generated_technical_documents",
  "SELECT storage_key,sha256 FROM enterprise_document_uploads WHERE state='CLEAN'",
 ):
  for key,digest in c.execute(sa.text(query)):
   if key in objects and objects[key]!=digest: raise ValueError('OBJECT_HASH_CONFLICT')
   objects[key]=digest
e.dispose()
print(json.dumps({'tables':result,'objects':objects},sort_keys=True))
"""


def database_state(docker, env, container, image, directory):
    raw = output(
        [
            *docker,
            "run",
            "--pull=never",
            "--rm",
            "--network",
            f"container:{container}",
            "--read-only",
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges:true",
            "--mount",
            f"type=bind,src={directory},dst=/bundle,readonly",
            image,
            "python",
            "-c",
            DATABASE_STATE,
        ],
        env=env,
    )
    return json.loads(raw)


def backup():
    private_directory(STATE)
    profile = read_profile(STATE / "profile.json")
    docker, env = docker_context()
    project = "smartao-r1-" + profile["recipe_id"][:12]
    require_owned_resources(docker, project, profile["recipe_id"], env)
    compose = [
        *docker,
        "compose",
        "-p",
        project,
        "--env-file",
        str(STATE / "compose.env"),
        "-f",
        str(ROOT / "docker-compose.yml"),
        "-f",
        str(ROOT / "compose.recette.yml"),
    ]
    rows = [
        json.loads(line)
        for line in output([*compose, "ps", "--format", "json"], env=env).splitlines()
    ]
    containers = {row["Service"]: row for row in rows if row["State"] == "running"}
    if not {"postgres", "backend"} <= containers.keys():
        raise ValueError("RUNNING_RECIPE_REQUIRED")
    postgres = containers["postgres"]["ID"]
    backend = containers["backend"]["ID"]
    image = output([*docker, "inspect", "--format", "{{.Image}}", backend], env=env)
    pg_image = output([*docker, "inspect", "--format", "{{.Image}}", postgres], env=env)
    volume = output(
        [
            *docker,
            "inspect",
            "--format",
            '{{range .Mounts}}{{if eq .Destination "/var/lib/smart_ao/dce-quarantine"}}'
            "{{.Name}}{{end}}{{end}}",
            backend,
        ],
        env=env,
    )
    if not volume or not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("LOCAL_RECIPE_STORAGE_REQUIRED")
    private_directory(STATE / "backups")
    directory = STATE / "backups" / (datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex)
    directory.mkdir(mode=0o700)
    lock_fd = os.open(STATE / "startup.lock", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        writers = [
            name
            for name in ("backend", "dce-processing-worker", "dce-retention-worker")
            if name in containers
        ]
        try:
            run([*compose, "stop", *writers], env=env)
            for name, command in (
                (
                    "database.dump",
                    [
                        *docker,
                        "exec",
                        postgres,
                        "pg_dump",
                        "-U",
                        "smartao_recette",
                        "-d",
                        "smartao_recette_r1",
                        "-Fc",
                    ],
                ),
                (
                    "quarantine.tar.gz",
                    [
                        *docker,
                        "run",
                        "--pull=never",
                        "--rm",
                        "--network",
                        "none",
                        "--read-only",
                        "--user",
                        "0",
                        "--cap-drop",
                        "ALL",
                        "--cap-add",
                        "DAC_OVERRIDE",
                        "--security-opt",
                        "no-new-privileges:true",
                        "--mount",
                        f"type=volume,src={volume},dst=/source,readonly",
                        image,
                        "tar",
                        "-czf",
                        "-",
                        "-C",
                        "/source",
                        ".",
                    ],
                ),
            ):
                with (directory / name).open("xb") as stream:
                    run(command, env=env, stdout=stream)
                (directory / name).chmod(0o600)
            (directory / "profile.json").write_bytes((STATE / "profile.json").read_bytes())
            (directory / "profile.json").chmod(0o600)
            state = database_state(docker, env, postgres, image, directory)
            manifest = {
                "kind": KIND,
                "created_at": datetime.now(UTC).isoformat(),
                "git_sha": output(["git", "rev-parse", "HEAD"]),
                "backend_image": image,
                "postgres_image": pg_image,
                "database_state": state,
                "files": {name: digest(directory / name) for name in sorted(FILES)},
            }
            (directory / "manifest.json").write_text(json.dumps(manifest, indent=2))
            (directory / "manifest.json").chmod(0o600)
            verify_bundle(directory)
        finally:
            run([*docker, "start", *(containers[name]["ID"] for name in writers)], env=env)
    return directory


def restore_check(directory):
    data = verify_bundle(directory)
    directory = directory.resolve()
    read_profile(directory / "profile.json")
    docker, env = docker_context()
    for field in ("backend_image", "postgres_image"):
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", data.get(field, "")):
            raise ValueError("PINNED_LOCAL_IMAGE_REQUIRED")
    name = "smartao-restore-" + uuid4().hex
    validate_restore_name(name)
    # Only a successfully created container ID may ever be removed.
    identifier = output(
        [
            *docker,
            "create",
            "--pull=never",
            "--name",
            name,
            "--network",
            "none",
            "--label",
            "com.smartao.restore_check=" + name,
            "--security-opt",
            "no-new-privileges:true",
            "-e",
            "POSTGRES_HOST_AUTH_METHOD=trust",
            "-e",
            "POSTGRES_USER=smartao_recette",
            "-e",
            "POSTGRES_DB=smartao_recette_r1",
            data["postgres_image"],
        ],
        env=env,
    )
    try:
        run([*docker, "start", identifier], env=env, stdout=subprocess.DEVNULL)
        for _ in range(60):
            ready = subprocess.run(
                [
                    *docker,
                    "exec",
                    identifier,
                    "pg_isready",
                    "-U",
                    "smartao_recette",
                    "-d",
                    "smartao_recette_r1",
                ],
                env=env,
                capture_output=True,
                timeout=10,
            )
            if ready.returncode == 0:
                break
            time.sleep(1)
        else:
            raise ValueError("ISOLATED_POSTGRES_NOT_READY")
        with (directory / "database.dump").open("rb") as source:
            run(
                [
                    *docker,
                    "exec",
                    "-i",
                    identifier,
                    "pg_restore",
                    "-U",
                    "smartao_recette",
                    "-d",
                    "smartao_recette_r1",
                    "--exit-on-error",
                    "--no-owner",
                    "--no-privileges",
                ],
                env=env,
                stdin=source,
            )
        restored = database_state(docker, env, identifier, data["backend_image"], directory)
        if restored != data["database_state"]:
            raise ValueError("RESTORED_DATABASE_MISMATCH")
        # Reuse the guarded extractor, never tar.extractall on an untrusted bundle.
        import tempfile

        from ops.verify_quarantine_restore import restore_archive

        with tempfile.TemporaryDirectory(prefix="smartao-restore-", dir=STATE) as temporary:
            root = Path(temporary)
            objects = root / "objects.tsv"
            objects.write_text(
                "".join(
                    f"{key}\t{value}\n"
                    for key, value in sorted(data["database_state"]["objects"].items())
                )
            )
            count = restore_archive(
                archive_path=directory / "quarantine.tar.gz",
                destination=root / "files",
                objects_manifest=objects,
            )
            files = sum(p.is_file() for p in (root / "files").rglob("*"))
        return {
            "database_tables": len(restored["tables"]),
            "database_rows": sum(t["count"] for t in restored["tables"].values()),
            "restored_files": files,
            "clean_objects_checked": count,
            "scope": "ISOLATED_RESTORE_ONLY_NOT_APPLICATION_ACCEPTANCE",
        }
    finally:
        run([*docker, "rm", "-f", "-v", identifier], env=env, stdout=subprocess.DEVNULL)


def main():
    global STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", help="Recette nommée, sinon installation conservée")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("backup")
    for command in ("verify", "restore-check"):
        commands.add_parser(command).add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.instance is not None:
        STATE, _, _ = installation_options(args.instance, None, None)
    if args.command == "backup":
        print(f"Sauvegarde privée locale : {backup()}")
    elif args.command == "verify":
        verify_bundle(args.directory)
        print("Paquet privé exact vérifié ; restauration non exécutée.")
    else:
        print(json.dumps(restore_check(args.directory), sort_keys=True))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    os.umask(0o077)
    try:
        main()
    except Exception as error:
        message = str(error)
        print(
            "Reprise interrompue : "
            + (message if re.fullmatch(r"[A-Z_]{1,80}", message) else type(error).__name__),
            file=sys.stderr,
        )
        raise SystemExit(1) from None

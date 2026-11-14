"""Start an owned, synthetic R1 installation; never reset or seed business acts."""

from __future__ import annotations

import argparse
import base64
import fcntl
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
KIND = "LOCAL_SYNTHETIC_R1"
URL = "http://localhost:5174"


def write_private(path: Path, data: dict[str, str] | str) -> None:
    if path.is_symlink() or (path.exists() and path.stat().st_mode & 0o077):
        raise ValueError("PRIVATE_FILE_REQUIRED")
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(json.dumps(data, indent=2) + "\n" if isinstance(data, dict) else data)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def read_profile(path: Path) -> dict[str, str]:
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_FILE_REQUIRED")
    data = json.loads(path.read_text())
    if (
        not isinstance(data, dict)
        or data.get("kind") != KIND
        or not re.fullmatch(r"[0-9a-f]{32}", data.get("recipe_id", ""))
        or not all(
            isinstance(data.get(key), str) and data[key]
            for key in ("email", "password", "db_password", "jwt_key", "totp_key")
        )
        or data["email"] != "patron@recette.smartao.invalid"
    ):
        raise ValueError("LOCAL_SYNTHETIC_PROFILE_REQUIRED")
    return data


def private_directory(directory: Path) -> None:
    if directory.is_symlink():
        raise ValueError("PRIVATE_DIRECTORY_REQUIRED")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    if directory.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_DIRECTORY_REQUIRED")


def prepare_profile(directory: Path) -> dict[str, str]:
    private_directory(directory)
    path = directory / "profile.json"
    if not path.exists() and not path.is_symlink():
        write_private(
            path,
            {
                "kind": KIND,
                "recipe_id": uuid4().hex,
                "email": "patron@recette.smartao.invalid",
                "password": secrets.token_urlsafe(24),
                "db_password": secrets.token_urlsafe(24),
                "jwt_key": secrets.token_urlsafe(48),
                "totp_key": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
            },
        )
    return read_profile(path)


def write_credentials(directory: Path, profile: dict[str, str], tenant_id: str) -> Path:
    path = directory / "credentials.json"
    write_private(
        path,
        {
            "url": URL,
            "tenant_id": tenant_id,
            "email": profile["email"],
            "password": profile["password"],
        },
    )
    return path


def compose_environment() -> dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("SMART_AO_", "POSTGRES_", "COMPOSE_"))
        and key not in {"DOCKER_HOST", "DOCKER_CONTEXT"}
    }


def validate_docker_endpoint(endpoint: str) -> str:
    if not endpoint.startswith("unix:///"):
        raise ValueError("LOCAL_DOCKER_REQUIRED")
    return endpoint


def validate_database(url: str) -> None:
    from sqlalchemy.engine import make_url

    parsed = make_url(url)
    if (
        parsed.drivername != "postgresql+psycopg"
        or parsed.host not in {"postgres", "127.0.0.1", "localhost", "::1"}
        or parsed.database != "smartao_recette_r1"
        or parsed.username != "smartao_recette"
    ):
        raise ValueError("SYNTHETIC_DATABASE_REQUIRED")


def initialize_patron(engine, profile: dict[str, str]) -> str:
    import sqlalchemy as sa
    from app.platform.persistence.models import TenantRecord
    from app.platform.security.authentication import Argon2idPasswordVerifier, UtcClock
    from app.platform.security.bootstrap import (
        Argon2idPasswordCredentialHasher,
        SecureBootstrapSecretGenerator,
        TenantBootstrapService,
    )
    from app.platform.security.models import (
        IdentityRecord,
        PasswordCredentialRecord,
        TenantMembershipRecord,
        TenantOwnerRecord,
    )
    from sqlalchemy.orm import sessionmaker

    validate_database(engine.url.render_as_string(hide_password=False))
    if profile.get("kind") != KIND:
        raise ValueError("LOCAL_SYNTHETIC_PROFILE_REQUIRED")
    slug = "recette-r1-" + profile["recipe_id"][:12]
    with engine.begin() as connection:
        sessions = sessionmaker(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        with sessions() as session:
            tenants = session.scalars(sa.select(TenantRecord)).all()
            if tenants:
                if len(tenants) != 1 or tenants[0].slug != slug:
                    raise ValueError("FOREIGN_RECIPE_STATE")
                tenant = tenants[0]
                identity = session.scalar(
                    sa.select(IdentityRecord).where(
                        IdentityRecord.email_normalized == profile["email"],
                        IdentityRecord.lifecycle == "ACTIVE",
                    )
                )
                member = session.scalar(
                    sa.select(TenantMembershipRecord).where(
                        TenantMembershipRecord.tenant_id == tenant.id,
                        TenantMembershipRecord.identity_id == (identity.id if identity else None),
                        TenantMembershipRecord.role == "PATRON_ADMIN",
                        TenantMembershipRecord.state == "ACTIVE",
                    )
                )
                owner = session.scalar(
                    sa.select(TenantOwnerRecord).where(
                        TenantOwnerRecord.tenant_id == tenant.id,
                        TenantOwnerRecord.membership_id == (member.id if member else None),
                        TenantOwnerRecord.ended_at.is_(None),
                    )
                )
                credential = session.scalar(
                    sa.select(PasswordCredentialRecord).where(
                        PasswordCredentialRecord.identity_id == (identity.id if identity else None),
                    )
                )
                if not (
                    identity
                    and member
                    and owner
                    and credential
                    and Argon2idPasswordVerifier().verify(
                        password_hash=credential.password_hash, password=profile["password"]
                    )
                ):
                    raise ValueError("PATRON_PROFILE_REVIEW_REQUIRED")
                return str(tenant.id)
        service = TenantBootstrapService(
            session_factory=sessions,
            password_hasher=Argon2idPasswordCredentialHasher(),
            bootstrap_secret_generator=SecureBootstrapSecretGenerator(),
            clock=UtcClock(),
        )
        provisioned = service.provision_tenant(slug=slug)
        service.complete_first_patron(
            tenant_id=provisioned.tenant_id,
            bootstrap_secret=provisioned.bootstrap_secret,
            email=profile["email"],
            password=profile["password"],
        )
        return str(provisioned.tenant_id)


def require_owned_resources(docker: list[str], project: str, recipe_id: str, env) -> None:
    for kind, listing, label in (
        ("container", ["ps", "-aq"], ".Config.Labels"),
        ("volume", ["volume", "ls", "-q"], ".Labels"),
    ):
        ids = subprocess.check_output(
            [*docker, *listing, "--filter", f"label=com.docker.compose.project={project}"],
            env=env,
            text=True,
        ).split()
        if ids:
            labels = subprocess.check_output(
                [
                    *docker,
                    kind,
                    "inspect",
                    "--format",
                    "{{index " + label + ' "com.smartao.recipe_id"}}',
                    *ids,
                ],
                env=env,
                text=True,
            ).splitlines()
            if any(value != recipe_id for value in labels):
                raise ValueError("FOREIGN_RECIPE_RESOURCES")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recette R1 locale synthétique, sans réinitialisation"
    )
    parser.add_argument("--bootstrap-only", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.bootstrap_only:
        import sqlalchemy as sa

        if os.getenv("SMART_AO_RECIPE_MODE") != KIND:
            raise ValueError("LOCAL_SYNTHETIC_PROFILE_REQUIRED")
        profile = read_profile(Path("/recette/profile.json"))
        url = os.environ["SMART_AO_DATABASE_URL"]
        validate_database(url)
        engine = sa.create_engine(url)
        try:
            print(json.dumps({"tenant_id": initialize_patron(engine, profile)}))
        finally:
            engine.dispose()
        return 0
    if os.getenv("SMART_AO_ENV", "development") != "development":
        raise ValueError("LOCAL_SYNTHETIC_PROFILE_REQUIRED")
    directory = ROOT / ".local-proofs/recette-r1"
    private_directory(directory)
    lock_fd = os.open(directory / "startup.lock", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        profile = prepare_profile(directory)
        host = (
            os.getenv("DOCKER_HOST")
            or subprocess.check_output(
                ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
                text=True,
            ).strip()
        )
        docker = ["docker", "--host", validate_docker_endpoint(host)]
        env = compose_environment()
        project = "smartao-r1-" + profile["recipe_id"][:12]
        require_owned_resources(docker, project, profile["recipe_id"], env)
        values = {
            "SMART_AO_RECIPE_ID": profile["recipe_id"],
            "SMART_AO_RECIPE_STATE_DIR": str(directory),
            "SMART_AO_RECIPE_UID": str(os.getuid()),
            "SMART_AO_RECIPE_GID": str(os.getgid()),
            "POSTGRES_DB": "smartao_recette_r1",
            "POSTGRES_USER": "smartao_recette",
            "POSTGRES_PASSWORD": profile["db_password"],
            "SMART_AO_DATABASE_URL": "postgresql+psycopg://smartao_recette:"
            + profile["db_password"]
            + "@postgres:5432/smartao_recette_r1",
            "SMART_AO_JWT_SIGNING_KEY": profile["jwt_key"],
            "SMART_AO_TOTP_ENCRYPTION_KEY": profile["totp_key"],
            "SMART_AO_RECIPE_PROJECT": project,
        }
        env_file = directory / "compose.env"
        write_private(env_file, "".join(f"{key}={value}\n" for key, value in values.items()))
        compose = [
            *docker,
            "compose",
            "--project-name",
            project,
            "--env-file",
            str(env_file),
            "-f",
            str(ROOT / "docker-compose.yml"),
            "-f",
            str(ROOT / "compose.recette.yml"),
        ]
        subprocess.run(
            [*compose, "build", "backend", "frontend"], env=env, check=True, timeout=1800
        )
        subprocess.run(
            [*compose, "up", "--no-build", "--wait", "--wait-timeout", "600"],
            env=env,
            check=True,
            timeout=660,
        )
        result = subprocess.run(
            [*compose, "run", "--rm", "--no-deps", "-T", "bootstrap"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        if result.returncode:
            raise ValueError("NATIVE_BOOTSTRAP_FAILED")
        receipt = write_credentials(directory, profile, json.loads(result.stdout)["tenant_id"])
        print(f"Recette synthétique : {URL}\nIdentifiants privés : {receipt}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        message = str(error)
        print(
            "Recette interrompue : "
            + (message if re.fullmatch(r"[A-Z_]{1,80}", message) else type(error).__name__),
            file=sys.stderr,
        )
        raise SystemExit(1) from None

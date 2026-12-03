"""Start an owned, synthetic R1 installation; never reset or seed business acts."""

from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
KIND = "LOCAL_SYNTHETIC_R1"
URL = "http://localhost:5174"


def build_corpus(sources: Path, method_source: Path) -> bytes:
    from docx import Document

    titles = {
        "rc": "Règlement de la consultation — École synthétique V2",
        "ccap": "CCAP — École synthétique V2",
        "cctp-lot-1": "CCTP — Lot 1 synthétique V2",
        "cctp-lot-2": "CCTP — Lot 2 synthétique V2",
        "dpgf": "DPGF — École synthétique V2",
        "bordereau": "Annexe — Inventaire synthétique V2",
        "planning": "Annexe — Calendrier synthétique V2",
        "pgc": "Annexe — Prévention synthétique V2",
    }

    def archive(entries: dict[str, bytes], *, preserve_order=False) -> bytes:
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as result:
            for name, data in entries.items() if preserve_order else sorted(entries.items()):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                result.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
        return output.getvalue()

    files = {}
    manifest = []

    def add_document(
        path: str, source: bytes, paragraphs: list[str], change: str, *, office_order=False
    ) -> None:
        document = Document()
        document.core_properties.comments = "DEVELOPMENT_SYNTHETIC_ONLY"
        for paragraph in paragraphs:
            document.add_paragraph(paragraph)
        raw = io.BytesIO()
        document.save(raw)
        with zipfile.ZipFile(raw) as package:
            # libmagic relies on normal Office member order, not only XML content.
            data = archive(
                {entry: package.read(entry) for entry in package.namelist()},
                preserve_order=office_order,
            )
        files[path] = data
        manifest.append(
            {
                "path": path,
                "sha256": hashlib.sha256(data).hexdigest(),
                "text_source_sha256": hashlib.sha256(source).hexdigest(),
                "change": change,
            }
        )

    for version in (1, 2):
        for name, title in titles.items():
            source = (sources / f"{name}.txt").read_bytes()
            paragraphs = source.decode("utf-8").splitlines()
            change = "Original text preserved"
            if version == 2:
                change = "Explicit synthetic title; original body preserved"
                if name == "bordereau":
                    paragraphs = [
                        "Inventaire de développement synthétique : "
                        "huit fichiers reçus dans cette version.",
                        "Aucune pièce ajoutée implicitement depuis la version initiale.",
                    ]
                    change = "Explicit title and rewritten synthetic inventory annex"
                paragraphs = [title, *paragraphs]
            add_document(f"v{version}/{name}.docx", source, paragraphs, change)
    method_text = method_source.read_bytes()
    add_document(
        "entreprise/methode.docx",
        method_text,
        method_text.decode("utf-8").splitlines(),
        "Declared synthetic internal method; no external certification",
    )
    # Keep the historical incomplete corpus; add a distinct native reference exercise.
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    reference_raw = method_source.with_name("r106_reference.json").read_bytes()
    reference = json.loads(reference_raw)
    if reference.get("purpose") != "DEVELOPMENT_SYNTHETIC_ONLY" or sorted(
        item["version"] for item in reference["versions"]
    ) != [1, 2]:
        raise ValueError("INVALID_REFERENCE_CORPUS")

    def add_reference_file(path, data):
        files[path] = data
        manifest.append(
            {
                "path": path,
                "sha256": hashlib.sha256(data).hexdigest(),
                "text_source_sha256": hashlib.sha256(reference_raw).hexdigest(),
                "change": "Explicit development reference; no real business facts",
            }
        )

    def add_workbook(path, sheet_name, rows, header_row, editable=()):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = sheet_name
        workbook.properties.creator = "SMART AO — DEVELOPMENT_SYNTHETIC_ONLY"
        workbook.properties.description = (
            "Source: r106_reference.json. No real price or compliance."
        )
        for row in rows:
            sheet.append(row)
        for row in sheet:
            for cell in row:
                cell.font = Font(name="Arial", size=10, color="000000")
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if cell.row == header_row:
                    cell.font = Font(name="Arial", size=10, bold=True, color="000000")
                    cell.fill = PatternFill("solid", fgColor="E7E6E6")
        for col in range(1, sheet.max_column + 1):
            sheet.column_dimensions[chr(64 + col)].width = 30 if sheet_name != "CRT" else 65
        for coordinate in editable:
            sheet[coordinate].fill = PatternFill("solid", fgColor="EDF5FF")
            sheet[coordinate].font = Font(name="Arial", size=10, color="000000")
            if sheet_name == "DPGF":
                sheet[coordinate].number_format = "#,##0.00"
        buffer = io.BytesIO()
        workbook.save(buffer)
        with zipfile.ZipFile(buffer) as z:
            parts = {name: z.read(name) for name in z.namelist()}
        core, dates = re.subn(
            r"(<dcterms:(?:created|modified)\b[^>]*>)[^<]*(</dcterms:(?:created|modified)>)",
            r"\g<1>2000-01-01T00:00:00Z\g<2>",
            parts["docProps/core.xml"].decode("utf-8"),
        )
        if dates != 2:
            raise ValueError("INVALID_REFERENCE_CORE")
        parts["docProps/core.xml"] = core.encode("utf-8")
        add_reference_file(path, archive(parts, preserve_order=True))

    for item in reference["versions"]:
        version = item["version"]
        if set(item["documents"]) != {"rc", "ccap", "cctp-lot-1", "inventaire"}:
            raise ValueError("INVALID_REFERENCE_CORPUS")
        quantity, unit_price = item["quantity"], item["unit_price_ht_minor"]
        if (
            type(quantity) is not int
            or not 0 < quantity <= 1000
            or type(unit_price) is not int
            or not 0 < unit_price <= 100000000
        ):
            raise ValueError("INVALID_REFERENCE_PRICES")
        for name, paragraphs in item["documents"].items():
            add_document(
                f"reference-v{version}/{name}.docx",
                reference_raw,
                paragraphs,
                "Explicit development reference; no real consultation",
                office_order=True,
            )
        add_workbook(
            f"reference-v{version}/CRT.xlsx",
            "CRT",
            [
                [
                    item.get(
                        "crt_title", f"CADRE DE RÉPONSE TECHNIQUE — RECETTE LOGICIELLE V{version}"
                    )
                ],
                ["Renseigner B5:B7. Proposition de recette, sans fait entreprise réel attesté."],
                [],
                ["Question acheteur", "Réponse proposée — à relire"],
                ["Méthode proposée", None],
                ["Ordonnancement proposé", None],
                ["Contrôles proposés et limites", None],
                ["Les moyens, capacités, assurances et validités réels restent UNKNOWN."],
                ["Exemple hors réponse : Proposition à relire depuis les sources exactes."],
            ],
            4,
            ("B5", "B6", "B7"),
        )
        add_workbook(
            f"reference-v{version}/DPGF.xlsx",
            "DPGF",
            [
                [f"DPGF — RECETTE LOGICIELLE V{version}"],
                ["Renseigner F7:H7 et H9, cellules bleues. Inconnu reste vide, jamais zéro."],
                [
                    "EUR, valeurs HT déclarées de test. Source : r106_reference.json ; "
                    "aucun prix réel."
                ],
                [],
                [],
                [
                    "Code",
                    "Désignation",
                    "Lot",
                    "Unité",
                    "Quantité acheteur",
                    "Quantité entreprise",
                    "PU HT entreprise",
                    "Montant HT entreprise",
                ],
                [
                    "REF-1",
                    "Prestation synthétique de recette",
                    "1",
                    "u",
                    quantity,
                    None,
                    None,
                    None,
                ],
                [],
                [
                    "Total HT déclaré des seules lignes choisies",
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                ],
            ],
            6,
            ("F7", "G7", "H7", "H9"),
        )
        add_workbook(
            f"entreprise/reference-prix-v{version}.xlsx",
            "Prix déclarés",
            [
                ["Code", "Désignation", "Unité", "Quantité", "Prix unitaire"],
                [
                    "REF-1",
                    f"Vente de recette déclarée V{version}, pas un prix réel",
                    "u",
                    quantity,
                    unit_price / 100,
                ],
            ],
            1,
        )
    add_document(
        "entreprise/reference-methode.docx",
        reference_raw,
        reference["method"],
        "Declared development proposal; no certification or real undertaking",
        office_order=True,
    )
    add_reference_file("reference-sources.json", reference_raw)

    files["manifest.json"] = json.dumps(
        {"purpose": "DEVELOPMENT_SYNTHETIC_ONLY", "files": manifest},
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
    ).encode()
    files["LIRE_AVANT_IMPORT.txt"] = (
        "Recette locale synthétique uniquement. Décompresser ce paquet.\n"
        "Le parcours natif courant utilise les six pièces de reference-v1, puis les six "
        "de reference-v2 dans un rectificatif explicite. Ne pas admettre ce ZIP global.\n"
        "Les huit DOCX de v1/v2 historiques sont conservés pour comparaison ; "
        "ils ne constituent pas le jeu positif courant.\n"
        "Le dossier entreprise contient une note de méthode distincte pour la bibliothèque ; "
        "ne pas l’ajouter au DCE acheteur.\n"
        "Aucun fichier ne confirme une exigence, une conformité ou un accord humain.\n"
        "V1 conserve ses ambiguïtés. V2 porte de nouveaux titres explicites ; "
        "l’inventaire devient une annexe, sans prétendre être une pièce de prix.\n"
    ).encode()
    files["LIRE_AVANT_IMPORT.txt"] += (
        "\nRéférence native complète, distincte du scénario à manques : admettre les six pièces "
        "de reference-v1 seulement, puis les six de reference-v2 pour le rectificatif. "
        "Ne pas mélanger ces dossiers avec v1/v2 historiques. V1 expose un intitulé RC "
        "insuffisant ; V2 le clarifie explicitement, sans reclasser V1 ni transférer d'accord.\n"
        "Les classeurs entreprise/reference-prix-vN.xlsx sont des sources de prix déclarées "
        "à importer dans C08, jamais des cadres acheteur. Les cadres CRT/DPGF acheteur "
        "restent vides jusqu'aux liaisons et relectures humaines.\n"
        "reference-sources.json contient toutes les hypothèses de test ; ses identifiants "
        "entreprise ne prouvent aucune existence légale. Aucun secret ni accord n'est prérempli.\n"
    ).encode()
    return archive(files)


def write_corpus(directory: Path, data: bytes) -> Path:
    path = directory / f"corpus-synthetique-r1-{hashlib.sha256(data).hexdigest()[:16]}.zip"
    if path.is_symlink() or (path.exists() and path.stat().st_mode & 0o077):
        raise ValueError("PRIVATE_FILE_REQUIRED")
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("CORPUS_CHANGED")
        return path
    fd, temporary = tempfile.mkstemp(dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return path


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


def write_credentials(
    directory: Path, profile: dict[str, str], tenant_id: str, *, url: str = URL
) -> Path:
    path = directory / "credentials.json"
    write_private(
        path,
        {
            "url": url,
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


def installation_options(instance, http_port, postgres_port):
    base = ROOT / ".local-proofs/recette-r1"
    if instance is None:
        if http_port is not None or postgres_port is not None:
            raise ValueError("NAMED_INSTALLATION_REQUIRED")
        return base, 5174, 55448
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", instance):
        raise ValueError("INVALID_INSTALLATION_NAME")
    private_directory(base)
    private_directory(base / "instances")
    directory = base / "instances" / instance
    private_directory(directory)
    lock_fd = os.open(directory / "startup.lock", os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        settings = directory / "installation.json"
        previous = None
        if settings.exists() or settings.is_symlink():
            if settings.is_symlink() or settings.stat().st_mode & 0o077:
                raise ValueError("PRIVATE_FILE_REQUIRED")
            previous = json.loads(settings.read_text())
            if previous.get("kind") != "LOCAL_R1_INSTALLATION_V1":
                raise ValueError("INVALID_INSTALLATION_PROFILE")
        http = http_port if http_port is not None else previous["http_port"] if previous else 5175
        pg = (
            postgres_port
            if postgres_port is not None
            else previous["postgres_port"]
            if previous
            else 55450
        )
        reserved = {5174, 5432, 8000, 55448, 55449}
        if (
            any(
                type(port) is not int or not 1024 <= port <= 65535 or port in reserved
                for port in (http, pg)
            )
            or http == pg
        ):
            raise ValueError("INVALID_INSTALLATION_PORT")
        current = {"kind": "LOCAL_R1_INSTALLATION_V1", "http_port": http, "postgres_port": pg}
        if previous is not None and previous != current:
            raise ValueError("INSTALLATION_PORTS_CHANGED")
        if previous is None:
            write_private(settings, json.dumps(current))
        return directory, http, pg


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recette R1 locale synthétique, sans réinitialisation"
    )
    parser.add_argument("--instance", help="Recette locale distincte, nom simple")
    parser.add_argument("--http-port", type=int)
    parser.add_argument("--postgres-port", type=int)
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
            corpus = build_corpus(Path("/recette/sources"), Path("/recette/entreprise/methode.txt"))
            print(
                json.dumps(
                    {
                        "tenant_id": initialize_patron(engine, profile),
                        "corpus_base64": base64.b64encode(corpus).decode("ascii"),
                    }
                )
            )
        finally:
            engine.dispose()
        return 0
    if os.getenv("SMART_AO_ENV", "development") != "development":
        raise ValueError("LOCAL_SYNTHETIC_PROFILE_REQUIRED")
    directory, http_port, postgres_port = installation_options(
        args.instance, args.http_port, args.postgres_port
    )
    url = URL if args.instance is None else f"http://127.0.0.1:{http_port}"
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
            "SMART_AO_RECIPE_HTTP_PORT": str(http_port),
            "SMART_AO_RECIPE_DB_PORT": str(postgres_port),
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
        payload = json.loads(result.stdout)
        encoded = payload["corpus_base64"]
        if not isinstance(encoded, str) or len(encoded) > 12_000_000:
            raise ValueError("CORPUS_TOO_LARGE")
        corpus_path = write_corpus(directory, base64.b64decode(encoded, validate=True))
        receipt = write_credentials(directory, profile, payload["tenant_id"], url=url)
        print(
            f"Recette synthétique : {url}\nIdentifiants privés : {receipt}\n"
            f"Pièces synthétiques V1/V2 : {corpus_path}"
        )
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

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


def test_corpus_bundle_is_reproducible_and_preserves_both_source_versions(tmp_path):
    import hashlib
    from io import BytesIO
    from uuid import uuid4
    from zipfile import ZipFile

    from app.modules.dce.application.classification import (
        ClassificationDocument,
        ClassificationFragment,
        _classify_document,
    )
    from docx import Document

    module = recipe()
    sources = Path(__file__).parents[1] / "fixtures/dce_l04_multilot"
    method_source = sources.parent / "r1_enterprise/methode.txt"
    first = module.build_corpus(sources, method_source)
    assert first == module.build_corpus(sources, method_source)
    with ZipFile(BytesIO(first)) as bundle:
        manifest = json.loads(bundle.read("manifest.json"))
        assert manifest["purpose"] == "DEVELOPMENT_SYNTHETIC_ONLY"
        assert len(manifest["files"]) == 33
        legacy = [
            row
            for row in manifest["files"]
            if row["path"].startswith(("v1/", "v2/")) or row["path"] == "entreprise/methode.docx"
        ]
        assert len(legacy) == 17
        assert {row["path"] for row in manifest["files"]} == set(bundle.namelist()) - {
            "manifest.json",
            "LIRE_AVANT_IMPORT.txt",
        }
        for row in manifest["files"]:
            data = bundle.read(row["path"])
            assert hashlib.sha256(data).hexdigest() == row["sha256"]
            if row not in legacy:
                continue
            document = Document(BytesIO(data))
            if row["path"].startswith("v1/"):
                original = (sources / (Path(row["path"]).stem + ".txt")).read_text().splitlines()
                assert [paragraph.text for paragraph in document.paragraphs] == original
            elif row["path"].startswith("v2/"):
                fragments = tuple(
                    ClassificationFragment(
                        uuid4(),
                        uuid4(),
                        i,
                        paragraph.text,
                        hashlib.sha256(paragraph.text.encode()).hexdigest(),
                    )
                    for i, paragraph in enumerate(document.paragraphs)
                )
                result = _classify_document(document=ClassificationDocument(uuid4(), fragments))
                assert result.status == "CLASSIFIED", row["path"]
            else:
                assert row["path"] == "entreprise/methode.docx"
                assert [
                    p.text for p in document.paragraphs
                ] == method_source.read_text().splitlines()
        assert "ne confirme" in bundle.read("LIRE_AVANT_IMPORT.txt").decode()
    directory = tmp_path / "recette"
    module.private_directory(directory)
    path = module.write_corpus(directory, first)
    assert path.read_bytes() == first
    assert path.stat().st_mode & 0o777 == 0o600
    assert module.write_corpus(directory, first) == path
    path.write_bytes(b"changed by operator")
    with pytest.raises(ValueError, match="CORPUS_CHANGED"):
        module.write_corpus(directory, first)


def test_corpus_bundle_does_not_follow_a_destination_symlink(tmp_path):
    import hashlib

    module = recipe()
    directory = tmp_path / "private"
    module.private_directory(directory)
    target = tmp_path / "operator-file"
    target.write_bytes(b"preserve")
    data = b"fixture"
    path = directory / ("corpus-synthetique-r1-" + hashlib.sha256(data).hexdigest()[:16] + ".zip")
    path.symlink_to(target)
    with pytest.raises(ValueError, match="PRIVATE_FILE_REQUIRED"):
        module.write_corpus(directory, data)
    assert target.read_bytes() == b"preserve"


def test_named_installation_has_private_state_and_stable_independent_ports(tmp_path, monkeypatch):
    m = recipe()
    monkeypatch.setattr(m, "ROOT", tmp_path)
    first = m.installation_options("r106", 5175, 55450)
    assert first == (tmp_path / ".local-proofs/recette-r1/instances/r106", 5175, 55450)
    assert m.installation_options("r106", None, None) == first
    with pytest.raises(ValueError, match="INSTALLATION_PORTS_CHANGED"):
        m.installation_options("r106", 5176, 55450)
    assert m.installation_options(None, None, None) == (
        tmp_path / ".local-proofs/recette-r1",
        5174,
        55448,
    )


@pytest.mark.parametrize(
    "name,http,pg",
    [
        ("../foreign", 5175, 55450),
        ("r106", 5174, 55450),
        ("r106", 5175, 55448),
        ("r106", 5175, 55449),
        ("r106", 80, 55450),
        ("r106", 5175, 70000),
        (None, 5175, 55450),
    ],
)
def test_installation_refuses_foreign_paths_and_reserved_ports(
    tmp_path, monkeypatch, name, http, pg
):
    m = recipe()
    monkeypatch.setattr(m, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        m.installation_options(name, http, pg)


def test_named_installation_refuses_configuration_during_an_active_start(tmp_path, monkeypatch):
    import fcntl

    m = recipe()
    monkeypatch.setattr(m, "ROOT", tmp_path)
    base = tmp_path / ".local-proofs/recette-r1"
    m.private_directory(base)
    m.private_directory(base / "instances")
    directory = base / "instances/r106"
    m.private_directory(directory)
    with (directory / "startup.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            m.installation_options("r106", 5175, 55450)
    assert not (directory / "installation.json").exists()


def test_reference_corpus_contains_native_buyer_frames_and_declared_price_sources():
    from io import BytesIO
    from zipfile import ZipFile

    from docx import Document
    from openpyxl import load_workbook

    m = recipe()
    fixtures = Path(__file__).parents[1] / "fixtures"
    raw = m.build_corpus(fixtures / "dce_l04_multilot", fixtures / "r1_enterprise/methode.txt")
    with ZipFile(BytesIO(raw)) as z:
        required = {
            "reference-v1/CRT.xlsx",
            "reference-v2/CRT.xlsx",
            "reference-v1/DPGF.xlsx",
            "reference-v2/DPGF.xlsx",
            "reference-v1/rc.docx",
            "reference-v2/rc.docx",
            "entreprise/reference-prix-v1.xlsx",
            "entreprise/reference-prix-v2.xlsx",
        }
        assert required <= set(z.namelist())
        from app.modules.membership.infrastructure.native_price_xlsx import inspect_native_price
        from app.modules.preparation.infrastructure.buyer_xlsx import inspect_template

        reference = json.loads(z.read("reference-sources.json"))
        for entry in reference["versions"]:
            for name, paragraphs in entry["documents"].items():
                document = Document(BytesIO(z.read(f"reference-v{entry['version']}/{name}.docx")))
                assert [p.text for p in document.paragraphs] == paragraphs
        for version in (1, 2):
            rc = "\n".join(
                p.text
                for p in Document(BytesIO(z.read(f"reference-v{version}/rc.docx"))).paragraphs
            )
            assert "RECETTE LOGICIELLE" in rc and "XLSX" in rc
            crt = load_workbook(BytesIO(z.read(f"reference-v{version}/CRT.xlsx")))
            assert crt["CRT"]["B5"].value is None and crt["CRT"]["A5"].value
            price = load_workbook(BytesIO(z.read(f"reference-v{version}/DPGF.xlsx")))
            assert all(price["DPGF"][cell].value is None for cell in ("F7", "G7", "H7"))
            regions = inspect_native_price(z.read(f"reference-v{version}/DPGF.xlsx"))["regions"]
            assert all(
                any(r["locator"] == "DPGF!" + cell and r["writable"] for r in regions)
                for cell in ("F7", "G7", "H7")
            )
            crt_regions = inspect_template(z.read(f"reference-v{version}/CRT.xlsx"))
            assert any(r.locator == "CRT!B5" for r in crt_regions)
            declared = load_workbook(BytesIO(z.read(f"entreprise/reference-prix-v{version}.xlsx")))
            assert declared.active["D2"].value > 0 and declared.active["E2"].value > 0
        assert z.read("reference-v1/DPGF.xlsx") != z.read("reference-v2/DPGF.xlsx")


def test_native_reference_office_files_are_recognized_by_the_real_mime_detector():
    from io import BytesIO
    from zipfile import ZipFile

    import magic

    fixtures = Path(__file__).parents[1] / "fixtures"
    raw = recipe().build_corpus(
        fixtures / "dce_l04_multilot", fixtures / "r1_enterprise/methode.txt"
    )
    with ZipFile(BytesIO(raw)) as z:
        paths = [
            name
            for name in z.namelist()
            if name.startswith("reference-v") or name.startswith("entreprise/reference-")
        ]
        for name in paths:
            expected = (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                if name.endswith(".docx")
                else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            assert magic.from_buffer(z.read(name), mime=True) == expected, name


def test_rectified_reference_contains_an_unambiguous_rc_for_native_processing():
    import hashlib
    from io import BytesIO
    from uuid import uuid4
    from zipfile import ZipFile

    from app.modules.dce.application.classification import (
        ClassificationDocument,
        ClassificationFragment,
        _classify_document,
    )
    from docx import Document

    fixtures = Path(__file__).parents[1] / "fixtures"
    raw = recipe().build_corpus(
        fixtures / "dce_l04_multilot", fixtures / "r1_enterprise/methode.txt"
    )
    with ZipFile(BytesIO(raw)) as z:
        results = []
        for version in (1, 2):
            document = Document(BytesIO(z.read(f"reference-v{version}/rc.docx")))
            fragments = tuple(
                ClassificationFragment(
                    uuid4(), uuid4(), i, p.text, hashlib.sha256(p.text.encode()).hexdigest()
                )
                for i, p in enumerate(document.paragraphs)
            )
            results.append(_classify_document(document=ClassificationDocument(uuid4(), fragments)))
        assert results[0].classification != "RC"
        assert results[1].status == "CLASSIFIED" and results[1].classification == "RC"


def test_rectified_reference_is_fully_classifiable_after_native_extraction():
    import hashlib
    from io import BytesIO
    from uuid import uuid4
    from zipfile import ZipFile

    import magic
    from app.modules.dce.application.classification import (
        ClassificationDocument,
        ClassificationFragment,
        _classify_document,
    )
    from app.modules.dce.application.extraction import _extract_fragments

    fixtures = Path(__file__).parents[1] / "fixtures"
    raw = recipe().build_corpus(
        fixtures / "dce_l04_multilot", fixtures / "r1_enterprise/methode.txt"
    )
    expected = {
        "rc.docx": "RC",
        "ccap.docx": "CCAP",
        "cctp-lot-1.docx": "CCTP",
        "inventaire.docx": "ANNEX",
        "CRT.xlsx": "ANNEX",
        "DPGF.xlsx": "DPGF",
    }
    with ZipFile(BytesIO(raw)) as z:
        for name, kind in expected.items():
            data = z.read("reference-v2/" + name)
            extracted = tuple(
                _extract_fragments(media_type=magic.from_buffer(data, mime=True), source_bytes=data)
            )
            assert extracted
            fragments = tuple(
                ClassificationFragment(
                    uuid4(), uuid4(), i, p.text, hashlib.sha256(p.text.encode()).hexdigest()
                )
                for i, p in enumerate(extracted)
            )
            result = _classify_document(document=ClassificationDocument(uuid4(), fragments))
            assert result.status == "CLASSIFIED" and result.classification == kind, name


def test_rectified_reference_yields_the_declared_offer_deadline_and_file_signals():
    import hashlib
    from io import BytesIO
    from uuid import uuid4
    from zipfile import ZipFile

    from app.modules.dce.application.analysis import (
        RcAnalysisSourceFragment,
        _project_rc_requirements,
    )
    from docx import Document

    fixtures = Path(__file__).parents[1] / "fixtures"
    raw = recipe().build_corpus(
        fixtures / "dce_l04_multilot", fixtures / "r1_enterprise/methode.txt"
    )
    with ZipFile(BytesIO(raw)) as z:
        doc = Document(BytesIO(z.read("reference-v2/rc.docx")))
        identity, extraction, classification = uuid4(), uuid4(), uuid4()
        sources = tuple(
            RcAnalysisSourceFragment(
                identity,
                extraction,
                uuid4(),
                i,
                p.text,
                hashlib.sha256(p.text.encode()).hexdigest(),
                "RC",
                "docx_paragraph",
                classification,
            )
            for i, p in enumerate(doc.paragraphs)
        )
        analysis = _project_rc_requirements(sources=sources, analysis_version="12")
        assert analysis.status == "COMPLETED"
        assert {"RC_CONTENT_OFFER", "RC_SUBMISSION_DEADLINE", "RC_FILE_CONSTRAINT"} <= {
            x.requirement_kind for x in analysis.observations
        }

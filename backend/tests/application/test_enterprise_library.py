from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from app.modules.enterprise.application.enterprise_commands import (
    CreateEnterpriseCompanyCommand,
    RegisterEnterpriseDocumentCommand,
)
from app.modules.enterprise.application.enterprise_library import (
    EnterpriseLibraryService,
    enterprise_library_handlers,
)
from app.modules.enterprise.infrastructure.library_reader import SqlAlchemyEnterpriseLibraryReader
from app.modules.enterprise.infrastructure.models import (
    EnterpriseCompanyRecord,
    EnterpriseDocumentRecord,
    EnterpriseDocumentUploadRecord,
)
from app.platform.events.dispatcher import CommandDispatcher, CommandExecutionError
from app.platform.persistence.models import DomainEventRecord, OutboxMessageRecord, TenantRecord
from app.platform.persistence.schema import EXPECTED_ALEMBIC_HEAD
from app.platform.security.authorization import AuthorizationPolicy
from app.platform.security.capabilities import capabilities_for
from app.platform.security.context import ActorContext, ActorKind, MembershipState
from app.platform.security.models import IdentityRecord, TenantMembershipRecord
from sqlalchemy.orm import Session, sessionmaker

NOW = datetime(2026, 8, 17, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def isolate_enterprise_records(database_engine: sa.Engine) -> None:
    with database_engine.begin() as connection:
        connection.execute(sa.text("TRUNCATE TABLE tenants, identities CASCADE"))


def _seed_patron(session_factory: sessionmaker[Session]) -> ActorContext:
    tenant_id = uuid4()
    identity_id = uuid4()
    membership_id = uuid4()
    with session_factory.begin() as session:
        session.add(
            TenantRecord(id=tenant_id, slug=f"tenant-{tenant_id.hex[:12]}", lifecycle="ACTIVE")
        )
        session.add(
            IdentityRecord(
                id=identity_id,
                email_normalized=f"patron-{identity_id.hex[:12]}@example.test",
                lifecycle="ACTIVE",
                email_verified_at=NOW,
            )
        )
        session.add(
            TenantMembershipRecord(
                id=membership_id,
                tenant_id=tenant_id,
                identity_id=identity_id,
                role="PATRON_ADMIN",
                state="ACTIVE",
                activated_at=NOW,
                revoked_at=None,
            )
        )
    return ActorContext(
        actor_id=identity_id,
        identity_id=identity_id,
        tenant_id=tenant_id,
        membership_id=membership_id,
        actor_kind=ActorKind.PATRON_ADMIN,
        membership_state=MembershipState.ACTIVE,
        capabilities=capabilities_for(ActorKind.PATRON_ADMIN),
        assigned_case_ids=frozenset(),
        session_id=uuid4(),
        authenticated_at=NOW,
        mfa_verified_at=NOW,
        correlation_id=uuid4(),
        assignment_scopes=(),
    )


def _service(session_factory: sessionmaker[Session]) -> EnterpriseLibraryService:
    return EnterpriseLibraryService(
        session_factory=session_factory,
        dispatcher=CommandDispatcher(
            session_factory=session_factory,
            handlers=enterprise_library_handlers(),
        ),
        policy=AuthorizationPolicy(),
        reader=SqlAlchemyEnterpriseLibraryReader(session_factory),
    )


def _company_command(*, company_id: UUID) -> CreateEnterpriseCompanyCommand:
    return CreateEnterpriseCompanyCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        company_id=company_id,
        legal_name="Bâtiments Karim SAS",
        trade_name="SMART BÂTIMENT",
        siren="123456789",
        siret="12345678900011",
        vat_number="FR12123456789",
        address_line1="12 rue des Métiers",
        postal_code="75001",
        city="Paris",
        country_code="FR",
    )


def _document_command(
    *, company_id: UUID, document_id: UUID, kind: str, expected_revision: int = 0
) -> RegisterEnterpriseDocumentCommand:
    return RegisterEnterpriseDocumentCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        company_id=company_id,
        document_id=document_id,
        expected_revision=expected_revision,
        document_kind=kind,
        document_label={
            "INSURANCE": "Attestation responsabilité civile",
            "KBIS": "Extrait Kbis",
            "RIB": "Relevé d’identité bancaire",
            "CANDIDATURE": "DC1 synthétique",
        }[kind],
        storage_object_id=uuid4(),
        original_filename=f"{kind.lower()}.pdf",
        issued_at=NOW,
        expires_at=None if kind == "RIB" else NOW + timedelta(days=365),
        sha256="a" * 64,
        verification_status="PENDING",
    )


def _seed_clean_upload(
    session_factory: sessionmaker[Session],
    actor: ActorContext,
    command: RegisterEnterpriseDocumentCommand,
) -> None:
    with session_factory.begin() as session:
        session.add(
            EnterpriseDocumentUploadRecord(
                id=command.storage_object_id,
                tenant_id=actor.tenant_id,
                company_id=command.company_id,
                document_id=command.document_id,
                document_kind=command.document_kind,
                document_label=command.document_label,
                original_filename=command.original_filename,
                storage_key=f"{actor.tenant_id}/{command.document_id}/{command.storage_object_id}.bin",
                expected_byte_size=10,
                actual_byte_size=10,
                sha256=command.sha256,
                media_type="application/pdf",
                state="CLEAN",
                scan_verdict="CLEAN",
                scanner_name="test-scanner",
                scanner_signature_version="test-1",
                scanned_at=NOW,
                expires_at=NOW + timedelta(hours=1),
                created_by_membership_id=actor.membership_id,
                command_id=uuid4(),
                idempotency_key=uuid4(),
                correlation_id=command.correlation_id,
            )
        )


@pytest.mark.db
@pytest.mark.security
def test_patron_creates_company_and_registers_enterprise_documents(
    session_factory: sessionmaker[Session],
) -> None:
    actor = _seed_patron(session_factory)
    company_id = uuid4()
    service = _service(session_factory)

    created = service.create_company(
        actor=actor,
        command=_company_command(company_id=company_id),
        now=NOW,
    )
    documents = []
    for expected_revision, kind in enumerate(("INSURANCE", "KBIS", "RIB")):
        document_command = _document_command(
            company_id=company_id,
            document_id=uuid4(),
            kind=kind,
            expected_revision=expected_revision,
        )
        _seed_clean_upload(session_factory, actor, document_command)
        documents.append(service.register_document(actor=actor, command=document_command, now=NOW))

    projection = service.read_company(actor=actor, now=NOW)
    assert created.result_code == "ENTERPRISE_COMPANY_CREATED"
    assert [document.verification_revision for document in projection.documents] == [0, 0, 0]
    assert all(document.sha256 == "a" * 64 for document in projection.documents)
    assert [item.result_code for item in documents] == [
        "ENTERPRISE_DOCUMENT_REGISTERED",
        "ENTERPRISE_DOCUMENT_REGISTERED",
        "ENTERPRISE_DOCUMENT_REGISTERED",
    ]
    with session_factory() as session:
        company = session.get(EnterpriseCompanyRecord, company_id)
        records = list(session.scalars(sa.select(EnterpriseDocumentRecord)))
        events = list(session.scalars(sa.select(DomainEventRecord)))
        outbox = list(session.scalars(sa.select(OutboxMessageRecord)))
    assert company is not None
    assert company.aggregate_revision == 3
    assert {record.document_kind for record in records} == {"INSURANCE", "KBIS", "RIB"}
    assert len(events) == 4
    assert len(outbox) == 4
    assert all("sha256" not in event.payload_json["data"] for event in events)
    assert all("storage_object_id" not in message.payload_json["data"] for message in outbox)


@pytest.mark.db
@pytest.mark.security
def test_replaying_company_command_is_idempotent_without_duplicate_company(
    session_factory: sessionmaker[Session],
) -> None:
    actor = _seed_patron(session_factory)
    command = _company_command(company_id=uuid4())
    service = _service(session_factory)

    first = service.create_company(actor=actor, command=command, now=NOW)
    replay = service.create_company(actor=actor, command=command, now=NOW)

    assert first.result_code == "ENTERPRISE_COMPANY_CREATED"
    assert replay.replayed is True
    with session_factory() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(EnterpriseCompanyRecord)) == 1
        assert session.scalar(sa.select(sa.func.count()).select_from(DomainEventRecord)) == 1


@pytest.mark.db
@pytest.mark.security
def test_company_revision_conflict_does_not_register_second_document(
    session_factory: sessionmaker[Session],
) -> None:
    actor = _seed_patron(session_factory)
    company_id = uuid4()
    service = _service(session_factory)
    service.create_company(actor=actor, command=_company_command(company_id=company_id), now=NOW)
    document = _document_command(company_id=company_id, document_id=uuid4(), kind="KBIS")
    _seed_clean_upload(session_factory, actor, document)
    stale = document.model_copy(update={"expected_revision": 99})

    with pytest.raises(CommandExecutionError, match="VERSION_CONFLICT"):
        service.register_document(actor=actor, command=stale, now=NOW)

    with session_factory() as session:
        assert session.scalar(sa.select(sa.func.count()).select_from(EnterpriseDocumentRecord)) == 0


def test_method_note_is_sourced_and_migration_preserves_history(session_factory, database_engine):
    import os
    from pathlib import Path

    from alembic import command as migration
    from alembic.config import Config

    actor = _seed_patron(session_factory)
    company_id = uuid4()
    service = _service(session_factory)
    service.create_company(actor=actor, command=_company_command(company_id=company_id), now=NOW)
    old = _document_command(company_id=company_id, document_id=uuid4(), kind="KBIS")
    _seed_clean_upload(session_factory, actor, old)
    service.register_document(actor=actor, command=old, now=NOW)
    config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", os.environ["SMART_AO_TEST_DATABASE_URL"])
    note = RegisterEnterpriseDocumentCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        correlation_id=uuid4(),
        company_id=company_id,
        document_id=uuid4(),
        expected_revision=1,
        document_kind="METHOD_NOTE",
        document_label="Méthode synthétique",
        storage_object_id=uuid4(),
        original_filename="methode.pdf",
        issued_at=NOW,
        expires_at=None,
        sha256="a" * 64,
    )
    migration.downgrade(config, "20261102_0147")
    migration.upgrade(config, "head")
    _seed_clean_upload(session_factory, actor, note)
    receipt = service.register_document(actor=actor, command=note, now=NOW)
    assert receipt.result_code == "ENTERPRISE_DOCUMENT_REGISTERED"
    projection = service.read_company(actor=actor, now=NOW)
    assert {document.document_kind for document in projection.documents} == {"METHOD_NOTE", "KBIS"}
    assert all(document.verification_status == "PENDING" for document in projection.documents)
    foreign = _seed_patron(session_factory)
    with pytest.raises(PermissionError, match="NOT_FOUND_OR_FORBIDDEN"):
        service.register_document(actor=foreign, command=note, now=NOW)
    with pytest.raises(RuntimeError, match="METHOD_NOTE_HISTORY_LOSS_REFUSED"):
        migration.downgrade(config, "20261102_0147")
    with session_factory() as session:
        assert session.get(EnterpriseDocumentRecord, note.document_id) is not None
        assert session.get(EnterpriseDocumentRecord, old.document_id) is not None


def test_candidature_migration_preserves_existing_documents_and_refuses_history_loss(
    session_factory,
):
    import os
    from pathlib import Path

    from alembic import command as migration
    from alembic.config import Config

    actor = _seed_patron(session_factory)
    company_id = uuid4()
    service = _service(session_factory)
    service.create_company(actor=actor, command=_company_command(company_id=company_id), now=NOW)
    old = _document_command(company_id=company_id, document_id=uuid4(), kind="KBIS")
    _seed_clean_upload(session_factory, actor, old)
    service.register_document(actor=actor, command=old, now=NOW)
    config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", os.environ["SMART_AO_TEST_DATABASE_URL"])
    migration.downgrade(config, "20261121_0150")
    migration.upgrade(config, "head")
    candidate = _document_command(
        company_id=company_id, document_id=uuid4(), kind="CANDIDATURE", expected_revision=1
    )
    _seed_clean_upload(session_factory, actor, candidate)
    with pytest.raises(RuntimeError, match="CANDIDATURE_HISTORY_LOSS_REFUSED"):
        migration.downgrade(config, "20261121_0150")
    receipt = service.register_document(actor=actor, command=candidate, now=NOW)
    assert receipt.result_code == "ENTERPRISE_DOCUMENT_REGISTERED"
    projection = service.read_company(actor=actor, now=NOW)
    assert {document.document_kind for document in projection.documents} == {"KBIS", "CANDIDATURE"}
    assert all(document.verification_status == "PENDING" for document in projection.documents)
    with pytest.raises(RuntimeError, match="CANDIDATURE_HISTORY_LOSS_REFUSED"):
        migration.downgrade(config, "20261121_0150")
    with session_factory() as session:
        assert session.get(EnterpriseDocumentRecord, candidate.document_id) is not None
        assert session.get(EnterpriseDocumentRecord, old.document_id) is not None
        assert (
            session.scalar(sa.text("SELECT version_num FROM alembic_version"))
            == EXPECTED_ALEMBIC_HEAD
        )

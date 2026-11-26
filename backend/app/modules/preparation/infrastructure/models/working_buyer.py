"""Append-only working wording, deliberately outside C10/P5 artifact registries."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.persistence.base import Base, TenantScopedRecord


class WorkingBuyerResponseRecord(TenantScopedRecord, Base):
    __tablename__ = "working_buyer_response_revisions"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["tenant_id", "package_id"],
            ["preparation_packages.tenant_id", "preparation_packages.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "membership_id"],
            ["tenant_memberships.tenant_id", "tenant_memberships.id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "package_id",
            "draft_id",
            "version",
            "revision",
            name="uq_working_buyer_revision",
        ),
        sa.CheckConstraint("version > 0 AND revision > 0", name="versions_positive"),
        sa.CheckConstraint(
            "state IN ('DRAFT','REVIEW_REQUESTED','REVIEWED_WITH_NOTES')", name="state"
        ),
        sa.CheckConstraint(
            "content_sha256 ~ '^[0-9a-f]{64}$' AND "
            "source_context_sha256 = encode(sha256(convert_to(source_context, 'UTF8')), 'hex')",
            name="integrity",
        ),
    )
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    package_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    draft_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    revision: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    state: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    content_sha256: Mapped[str] = mapped_column(sa.CHAR(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(sa.String(700), nullable=False)
    source_context: Mapped[str] = mapped_column(sa.Text, nullable=False)
    source_context_sha256: Mapped[str] = mapped_column(sa.CHAR(64), nullable=False)
    authoring_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    review_note: Mapped[str | None] = mapped_column(sa.String(2000))
    actor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    membership_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    command_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)

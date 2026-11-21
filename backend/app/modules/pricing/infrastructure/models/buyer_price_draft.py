"""Tenant-owned private price roots and immutable, exact working bytes."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.platform.persistence.base import Base, TenantScopedRecord


class BuyerPriceDraftRecord(TenantScopedRecord, Base):
    __tablename__ = "buyer_price_drafts"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["tenant_id", "case_id"], ["cases.tenant_id", "cases.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("tenant_id", "id", "case_id", name="uq_buyer_price_draft_case"),
        sa.CheckConstraint("aggregate_revision > 0", name="revision_positive"),
        sa.Index("ix_buyer_price_drafts_case", "tenant_id", "case_id", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, index=True)
    case_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    aggregate_revision: Mapped[int] = mapped_column(sa.Integer, nullable=False)


class BuyerPriceDraftVersionRecord(TenantScopedRecord, Base):
    __tablename__ = "buyer_price_draft_versions"
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["tenant_id", "document_id", "case_id"],
            ["buyer_price_drafts.tenant_id", "buyer_price_drafts.id", "buyer_price_drafts.case_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "case_id", "report_id"],
            [
                "financial_report_snapshots.tenant_id",
                "financial_report_snapshots.case_id",
                "financial_report_snapshots.id",
            ],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patron_membership_id"],
            ["tenant_memberships.tenant_id", "tenant_memberships.id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "tenant_id", "document_id", "version", name="uq_buyer_price_draft_version"
        ),
        sa.CheckConstraint("version > 0 AND report_revision >= 0", name="versions_positive"),
        sa.CheckConstraint(
            "content_sha256 ~ '^[0-9a-f]{64}$' AND "
            "encode(sha256(convert_to(content_text, 'UTF8')), 'hex') = content_sha256",
            name="content_integrity",
        ),
        sa.CheckConstraint(
            "octet_length(content_text) BETWEEN 1 AND 131072 AND "
            "content_text::jsonb @> "
            '\'{"state":"PRIVATE_PREVIEW","coverage":"UNKNOWN","gate_effect":"NONE",'
            '"schema_version": 1}\'::jsonb',
            name="private_content",
        ),
        sa.Index("ix_buyer_price_versions_case", "tenant_id", "case_id", "created_at"),
    )
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    document_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    case_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    report_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    report_revision: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    content_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    content_sha256: Mapped[str] = mapped_column(sa.CHAR(64), nullable=False)
    patron_membership_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)

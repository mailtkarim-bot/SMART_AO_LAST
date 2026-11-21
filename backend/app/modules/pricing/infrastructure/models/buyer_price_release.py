"""Private append-only evidence of the Patron's commercial content decision."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.platform.persistence.base import Base

buyer_price_release_acts = sa.Table(
    "buyer_price_release_acts",
    Base.metadata,
    sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True),
    sa.Column("id", UUID(as_uuid=True), primary_key=True),
    sa.Column("case_id", UUID(as_uuid=True), nullable=False),
    sa.Column("document_id", UUID(as_uuid=True), nullable=False),
    sa.Column("version", sa.Integer, nullable=False),
    sa.Column("private_sha256", sa.CHAR(64), nullable=False),
    sa.Column("commercial_sha256", sa.CHAR(64), nullable=False),
    sa.Column("commercial_content", sa.Text, nullable=False),
    sa.Column("justification", sa.String(2000), nullable=False),
    sa.Column("patron_membership_id", UUID(as_uuid=True), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("dce_version_id", UUID(as_uuid=True)),
    sa.Column("case_scope_fingerprint", sa.CHAR(64), nullable=False),
    sa.Column("case_revision", sa.Integer, nullable=False),
    sa.ForeignKeyConstraint(
        ["tenant_id", "document_id", "case_id"],
        ["buyer_price_drafts.tenant_id", "buyer_price_drafts.id", "buyer_price_drafts.case_id"],
    ),
    sa.ForeignKeyConstraint(
        ["tenant_id", "document_id", "version"],
        [
            "buyer_price_draft_versions.tenant_id",
            "buyer_price_draft_versions.document_id",
            "buyer_price_draft_versions.version",
        ],
    ),
    sa.ForeignKeyConstraint(
        ["tenant_id", "patron_membership_id"],
        ["tenant_memberships.tenant_id", "tenant_memberships.id"],
    ),
    sa.ForeignKeyConstraint(
        ["tenant_id", "dce_version_id"], ["dce_versions.tenant_id", "dce_versions.id"]
    ),
    sa.Index("ix_price_release_document", "tenant_id", "case_id", "document_id", "version"),
)

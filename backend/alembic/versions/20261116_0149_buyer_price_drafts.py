"""Private working price versions, without publication or submission authority."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "20261116_0149"
down_revision = "20261115_0148"
branch_labels = None
depends_on = None


def _times():
    return (
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def upgrade():
    op.create_unique_constraint(
        "uq_financial_snapshot__tenant_case_id",
        "financial_report_snapshots",
        ["tenant_id", "case_id", "id"],
    )
    op.create_table(
        "buyer_price_drafts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", UUID(as_uuid=True), nullable=False),
        sa.Column("aggregate_revision", sa.Integer, nullable=False),
        *_times(),
        sa.ForeignKeyConstraint(
            ["tenant_id", "case_id"], ["cases.tenant_id", "cases.id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("tenant_id", "id", "case_id", name="uq_buyer_price_draft_case"),
        sa.CheckConstraint("aggregate_revision > 0", name="revision_positive"),
    )
    op.create_index("ix_buyer_price_drafts_tenant_id", "buyer_price_drafts", ["tenant_id"])
    op.create_index(
        "ix_buyer_price_drafts_case", "buyer_price_drafts", ["tenant_id", "case_id", "created_at"]
    )
    op.create_table(
        "buyer_price_draft_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", UUID(as_uuid=True), nullable=False),
        sa.Column("case_id", UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("report_id", UUID(as_uuid=True), nullable=False),
        sa.Column("report_revision", sa.Integer, nullable=False),
        sa.Column("content_text", sa.Text, nullable=False),
        sa.Column("content_sha256", sa.CHAR(64), nullable=False),
        sa.Column("patron_membership_id", UUID(as_uuid=True), nullable=False),
        *_times(),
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
    )
    op.create_index(
        "ix_buyer_price_draft_versions_tenant_id", "buyer_price_draft_versions", ["tenant_id"]
    )
    op.create_index(
        "ix_buyer_price_versions_case",
        "buyer_price_draft_versions",
        ["tenant_id", "case_id", "created_at"],
    )
    op.execute("""CREATE FUNCTION guard_buyer_price_draft_history() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'buyer price draft history is append-only'; END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER trg_buyer_price_draft_history
        BEFORE UPDATE OR DELETE ON buyer_price_draft_versions
        FOR EACH ROW EXECUTE FUNCTION guard_buyer_price_draft_history();""")


def downgrade():
    connection = op.get_bind()
    connection.execute(
        sa.text(
            "LOCK TABLE buyer_price_drafts, buyer_price_draft_versions IN ACCESS EXCLUSIVE MODE"
        )
    )
    if connection.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM buyer_price_drafts) OR "
            "EXISTS(SELECT 1 FROM buyer_price_draft_versions)"
        )
    ):
        raise RuntimeError("BUYER_PRICE_DRAFT_HISTORY_DOWNGRADE_REFUSED")
    op.execute("DROP TRIGGER trg_buyer_price_draft_history ON buyer_price_draft_versions")
    op.execute("DROP FUNCTION guard_buyer_price_draft_history()")
    op.drop_table("buyer_price_draft_versions")
    op.drop_table("buyer_price_drafts")
    op.drop_constraint(
        "uq_financial_snapshot__tenant_case_id", "financial_report_snapshots", type_="unique"
    )

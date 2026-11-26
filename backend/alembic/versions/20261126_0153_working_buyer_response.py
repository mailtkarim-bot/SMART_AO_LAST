"""Keep non-releaseable buyer wording and exact human reading history separate."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261126_0153"
down_revision = "20261123_0152"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "working_buyer_response_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("package_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("draft_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("content_sha256", sa.CHAR(64), nullable=False),
        sa.Column("storage_key", sa.String(700), nullable=False),
        sa.Column("source_context", sa.Text(), nullable=False),
        sa.Column("source_context_sha256", sa.CHAR(64), nullable=False),
        sa.Column("authoring_json", postgresql.JSONB(), nullable=False),
        sa.Column("review_note", sa.String(2000)),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("membership_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("command_id", postgresql.UUID(as_uuid=True), nullable=False),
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
    op.create_index(
        "ix_working_buyer_response_revisions_tenant_id",
        "working_buyer_response_revisions",
        ["tenant_id"],
    )
    op.execute("""CREATE FUNCTION guard_working_buyer_history() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'working buyer response history is append-only'; END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER trg_working_buyer_history BEFORE UPDATE OR DELETE
        ON working_buyer_response_revisions FOR EACH ROW
        EXECUTE FUNCTION guard_working_buyer_history();""")


def downgrade():
    db = op.get_bind()
    db.execute(sa.text("LOCK TABLE working_buyer_response_revisions IN ACCESS EXCLUSIVE MODE"))
    if db.scalar(sa.text("SELECT EXISTS(SELECT 1 FROM working_buyer_response_revisions)")):
        raise RuntimeError("WORKING_BUYER_HISTORY_LOSS_REFUSED")
    op.drop_table("working_buyer_response_revisions")
    op.execute("DROP FUNCTION guard_working_buyer_history()")

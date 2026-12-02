"""Versioned native price bytes and separate append-only release acts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "20261129_0154"
down_revision = "20261126_0153"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "native_price_artifacts",
        sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("case_id", UUID(as_uuid=True), nullable=False),
        sa.Column("case_revision", sa.Integer, nullable=False),
        sa.Column("case_scope_fingerprint", sa.CHAR(64), nullable=False),
        sa.Column("dce_version_id", UUID(as_uuid=True), nullable=False),
        sa.Column("report_id", UUID(as_uuid=True), nullable=False),
        sa.Column("report_revision", sa.Integer, nullable=False),
        sa.Column("template_document_id", UUID(as_uuid=True), nullable=False),
        sa.Column("template_sha256", sa.CHAR(64), nullable=False),
        sa.Column("template_content", sa.LargeBinary, nullable=False),
        sa.Column("source_json", sa.Text, nullable=False),
        sa.Column("source_sha256", sa.CHAR(64), nullable=False),
        sa.Column("content", sa.LargeBinary, nullable=False),
        sa.Column("content_sha256", sa.CHAR(64), nullable=False),
        sa.Column("review_json", JSONB, nullable=False),
        sa.Column("missing_json", JSONB, nullable=False),
        sa.Column("patron_membership_id", UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "document_id", "version", name="uq_native_price_version"),
        sa.UniqueConstraint("tenant_id", "case_id", "id", name="uq_native_price_case"),
        sa.UniqueConstraint(
            "tenant_id", "id", "source_sha256", "content_sha256", name="uq_native_price_bytes"
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "case_id", "report_id"],
            [
                "financial_report_snapshots.tenant_id",
                "financial_report_snapshots.case_id",
                "financial_report_snapshots.id",
            ],
        ),
        sa.ForeignKeyConstraint(["tenant_id", "case_id"], ["cases.tenant_id", "cases.id"]),
        sa.ForeignKeyConstraint(
            ["tenant_id", "dce_version_id"], ["dce_versions.tenant_id", "dce_versions.id"]
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "template_document_id"], ["dce_documents.tenant_id", "dce_documents.id"]
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patron_membership_id"],
            ["tenant_memberships.tenant_id", "tenant_memberships.id"],
        ),
        sa.CheckConstraint(
            "version>0 AND case_revision>=0 AND report_revision>=0", name="versions_positive"
        ),
        sa.CheckConstraint(
            "octet_length(content) BETWEEN 1"
            " AND 5242880"
            " AND encode(sha256(content),'hex')=content_sha256",
            name="content_integrity",
        ),
        sa.CheckConstraint(
            "octet_length(template_content) BETWEEN 1"
            " AND 5242880"
            " AND encode(sha256(template_content),'hex')=template_sha256",
            name="template_integrity",
        ),
        sa.CheckConstraint(
            "octet_length(source_json) BETWEEN 1"
            " AND 262144"
            " AND encode(sha256(convert_to(source_json,'UTF8')),'hex')=source_sha256",
            name="source_integrity",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(source_json::jsonb)='object'"
            ' AND source_json::jsonb @> \'{"schema_version": 1,"coverage":"UNKN'
            'OWN","gate_effect":"NONE"}\'::jsonb'
            " AND source_json::jsonb ?& ARRAY['template','items','bindings','l"
            "ines','case_id','report_id','report_revision']"
            " AND jsonb_typeof(review_json)='object'"
            " AND jsonb_typeof(missing_json)='array'",
            name="source_schema",
        ),
    )
    op.create_table(
        "native_price_releases",
        sa.Column("tenant_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", UUID(as_uuid=True), nullable=False),
        sa.Column("artifact_id", UUID(as_uuid=True), nullable=False),
        sa.Column("source_sha256", sa.CHAR(64), nullable=False),
        sa.Column("content_sha256", sa.CHAR(64), nullable=False),
        sa.Column("justification", sa.String(2000), nullable=False),
        sa.Column("patron_membership_id", UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "case_id", "artifact_id"],
            [
                "native_price_artifacts.tenant_id",
                "native_price_artifacts.case_id",
                "native_price_artifacts.id",
            ],
            name="fk_native_release_artifact_case",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "artifact_id", "source_sha256", "content_sha256"],
            [
                "native_price_artifacts.tenant_id",
                "native_price_artifacts.id",
                "native_price_artifacts.source_sha256",
                "native_price_artifacts.content_sha256",
            ],
            name="fk_native_release_artifact_bytes",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "patron_membership_id"],
            ["tenant_memberships.tenant_id", "tenant_memberships.id"],
        ),
        sa.CheckConstraint("length(trim(justification))>0", name="justification_required"),
    )
    op.create_index(
        "ix_native_price_case", "native_price_artifacts", ["tenant_id", "case_id", "created_at"]
    )
    op.create_index(
        "ix_native_price_release_case",
        "native_price_releases",
        ["tenant_id", "case_id", "created_at"],
    )
    for name in ("native_price_artifacts", "native_price_releases"):
        op.execute(
            f"CREATE TRIGGER trg_{name}_history BEFORE UPDATE OR DELETE ON {name} "
            "FOR EACH ROW EXECUTE FUNCTION guard_buyer_price_draft_history()"
        )


def downgrade():
    connection = op.get_bind()
    connection.execute(
        sa.text("LOCK TABLE native_price_artifacts,native_price_releases IN ACCESS EXCLUSIVE MODE")
    )
    if connection.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM native_price_artifacts) OR EXISTS(SEL"
            "ECT 1 FROM native_price_releases)"
        )
    ):
        raise RuntimeError("NATIVE_PRICE_HISTORY_DOWNGRADE_REFUSED")
    op.drop_table("native_price_releases")
    op.drop_table("native_price_artifacts")

"""Add exact buyer XLSX response artifacts without rewriting prior formats."""

import sqlalchemy as sa
from alembic import op

revision = "20261123_0152"
down_revision = "20261122_0151"
branch_labels = None
depends_on = None


def _formats(values):
    for table in ("generated_technical_documents", "technical_response_drafts"):
        name = op.f(f"ck_{table}__content_format")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"content_format IN ({values})")


def _provenance(formats):
    name = op.f("ck_technical_response_drafts__content_provenance")
    op.drop_constraint(name, "technical_response_drafts", type_="check")
    op.create_check_constraint(
        name,
        "technical_response_drafts",
        "(content_format = 'MARKDOWN' AND content_provenance_json IS NULL) OR "
        f"(content_format IN ({formats}) AND content_provenance_json IS NOT NULL "
        "AND jsonb_typeof(content_provenance_json) = 'object')",
    )


def upgrade():
    _formats("'MARKDOWN','DOCX','XLSX'")
    _provenance("'DOCX','XLSX'")
    name = op.f("ck_generated_technical_documents__docx_technical_only")
    op.drop_constraint(name, "generated_technical_documents", type_="check")
    op.create_check_constraint(
        name,
        "generated_technical_documents",
        "content_format = 'MARKDOWN' OR document_kind = 'TECHNICAL_RESPONSE'",
    )


def downgrade():
    db = op.get_bind()
    db.execute(
        sa.text(
            "LOCK TABLE generated_technical_documents, technical_response_drafts "
            "IN ACCESS EXCLUSIVE MODE"
        )
    )
    if db.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM generated_technical_documents "
            "WHERE content_format='XLSX') OR EXISTS(SELECT 1 FROM technical_response_drafts "
            "WHERE content_format='XLSX')"
        )
    ):
        raise RuntimeError("XLSX_HISTORY_LOSS_REFUSED")
    _formats("'MARKDOWN','DOCX'")
    _provenance("'DOCX'")
    name = op.f("ck_generated_technical_documents__docx_technical_only")
    op.drop_constraint(name, "generated_technical_documents", type_="check")
    op.create_check_constraint(
        name,
        "generated_technical_documents",
        "content_format <> 'DOCX' OR document_kind = 'TECHNICAL_RESPONSE'",
    )

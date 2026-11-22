"""Non-financial candidature pieces with independently declared documentary expiry."""

import sqlalchemy as sa
from alembic import op

revision = "20261122_0151"
down_revision = "20261121_0150"
branch_labels = None
depends_on = None
_TABLES = ("enterprise_documents", "enterprise_document_uploads")


def _kinds(value):
    for table in _TABLES:
        name = op.f(f"ck_{table}__document_kind")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"document_kind IN ({value})")


def upgrade():
    op.add_column(
        "enterprise_document_uploads",
        sa.Column("document_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_enterprise_document_uploads__document_expiry_scope"),
        "enterprise_document_uploads",
        "document_kind = 'CANDIDATURE' OR document_expires_at IS NULL",
    )
    _kinds("'INSURANCE', 'KBIS', 'RIB', 'METHOD_NOTE', 'CANDIDATURE'")


def downgrade():
    connection = op.get_bind()
    connection.execute(
        sa.text(
            "LOCK TABLE enterprise_documents, enterprise_document_uploads IN ACCESS EXCLUSIVE MODE"
        )
    )
    if connection.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM enterprise_documents WHERE document_kind='CANDIDATURE') "
            "OR EXISTS(SELECT 1 FROM enterprise_document_uploads WHERE document_kind='CANDIDATURE')"
        )
    ):
        raise RuntimeError("CANDIDATURE_HISTORY_LOSS_REFUSED")
    _kinds("'INSURANCE', 'KBIS', 'RIB', 'METHOD_NOTE'")
    op.drop_constraint(
        op.f("ck_enterprise_document_uploads__document_expiry_scope"),
        "enterprise_document_uploads",
        type_="check",
    )
    op.drop_column("enterprise_document_uploads", "document_expires_at")

"""Admit sourced method notes without changing permissions or annex export rules."""

import sqlalchemy as sa
from alembic import op

revision = "20261115_0148"
down_revision = "20261102_0147"
branch_labels = None
depends_on = None

_TABLES = ("enterprise_documents", "enterprise_document_uploads")


def _replace_constraint(kinds: str) -> None:
    for table in _TABLES:
        name = op.f(f"ck_{table}__document_kind")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"document_kind IN ({kinds})")


def upgrade() -> None:
    _replace_constraint("'INSURANCE', 'KBIS', 'RIB', 'METHOD_NOTE'")


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        sa.text(
            "LOCK TABLE enterprise_documents, enterprise_document_uploads IN ACCESS EXCLUSIVE MODE"
        )
    )
    if connection.scalar(
        sa.text(
            "SELECT EXISTS(SELECT 1 FROM enterprise_documents WHERE document_kind='METHOD_NOTE') "
            "OR EXISTS(SELECT 1 FROM enterprise_document_uploads WHERE document_kind='METHOD_NOTE')"
        )
    ):
        raise RuntimeError("METHOD_NOTE_HISTORY_LOSS_REFUSED")
    _replace_constraint("'INSURANCE', 'KBIS', 'RIB'")

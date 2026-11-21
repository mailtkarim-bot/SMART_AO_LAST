"""Append-only human price release on exact source and commercial bytes."""

import sqlalchemy as sa
from alembic import op

revision = "20261121_0150"
down_revision = "20261116_0149"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE buyer_price_release_acts (
            id uuid NOT NULL,
            tenant_id uuid NOT NULL,
            case_id uuid NOT NULL,
            document_id uuid NOT NULL,
            version integer NOT NULL CHECK(version>0),
            private_sha256 char(64) NOT NULL CHECK(private_sha256 ~ '^[0-9a-f]{64}$'),
            commercial_sha256 char(64) NOT NULL,
            commercial_content text NOT NULL,
            justification varchar(2000) NOT NULL CHECK(length(trim(justification))>0),
            patron_membership_id uuid NOT NULL,
            created_at timestamptz NOT NULL,
            dce_version_id uuid,
            case_scope_fingerprint char(64) NOT NULL,
            case_revision integer NOT NULL,
            FOREIGN KEY(tenant_id,dce_version_id) REFERENCES dce_versions(tenant_id,id),
            PRIMARY KEY(tenant_id,id),
            FOREIGN KEY(tenant_id,document_id,case_id)
                REFERENCES buyer_price_drafts(tenant_id,id,case_id),
            FOREIGN KEY(tenant_id,document_id,version)
                REFERENCES buyer_price_draft_versions(tenant_id,document_id,version),
            FOREIGN KEY(tenant_id,patron_membership_id)
                REFERENCES tenant_memberships(tenant_id,id),
            CHECK(octet_length(commercial_content) BETWEEN 1 AND 131072),
            CHECK(encode(sha256(convert_to(commercial_content,'UTF8')),'hex')=commercial_sha256)
        );
        CREATE INDEX ix_price_release_document
            ON buyer_price_release_acts(tenant_id,case_id,document_id,version);
        CREATE TRIGGER trg_price_release_history BEFORE UPDATE OR DELETE
            ON buyer_price_release_acts FOR EACH ROW
            EXECUTE FUNCTION guard_buyer_price_draft_history();
    """)


def downgrade():
    connection = op.get_bind()
    connection.execute(sa.text("LOCK TABLE buyer_price_release_acts IN ACCESS EXCLUSIVE MODE"))
    if connection.scalar(sa.text("SELECT EXISTS(SELECT 1 FROM buyer_price_release_acts)")):
        raise RuntimeError("BUYER_PRICE_RELEASE_HISTORY_DOWNGRADE_REFUSED")
    op.drop_table("buyer_price_release_acts")

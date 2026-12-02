from alembic import command
from alembic.config import Config
from sqlalchemy import text
from tests.db.test_buyer_price_drafts_workflow import _saved_price
from tests.support.database import ALEMBIC_INI, DATABASE_URL


def test_empty_native_roundtrip_preserves_legacy_price_bytes(session_factory):
    saved = _saved_price(session_factory)
    client = saved.client
    path = f"/api/v1/patron/cases/{saved.case_id}/buyer-price-drafts/"
    path += saved.command["document_id"] + "/versions/1/file"
    before = client.get(path, headers=saved.headers)
    assert before.status_code == 200
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", DATABASE_URL)
    command.downgrade(config, "20261126_0153")
    assert client.get(path, headers=saved.headers).content == before.content
    command.upgrade(config, "head")
    after = client.get(path, headers=saved.headers)
    assert (
        after.content == before.content
        and after.headers["x-content-sha256"] == before.headers["x-content-sha256"]
    )
    with session_factory() as s:
        assert s.scalar(text("SELECT version_num FROM alembic_version")) == "20261129_0154"

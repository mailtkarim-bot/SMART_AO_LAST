from uuid import uuid4

import pytest
from app.modules.membership.application.buyer_price_draft_commands import ReleaseBuyerPriceCommand
from pydantic import ValidationError


def payload():
    return {
        "command_id": uuid4(),
        "idempotency_key": uuid4(),
        "case_id": uuid4(),
        "document_id": uuid4(),
        "version": 2,
        "expected_case_revision": 1,
        "expected_private_sha256": "a" * 64,
        "expected_commercial_sha256": "b" * 64,
        "human_confirmed": True,
        "justification": "Relecture du contenu commercial exact",
    }


def test_release_binds_private_and_commercial_versions():
    command = ReleaseBuyerPriceCommand(**payload())
    assert command.version == 2
    assert command.expected_private_sha256 != command.expected_commercial_sha256


@pytest.mark.parametrize(
    "change",
    [
        {"human_confirmed": False},
        {"human_confirmed": "true"},
        {"version": True},
        {"justification": " "},
        {"expected_private_sha256": ""},
        {"expected_commercial_sha256": "unknown"},
        {"actor_id": str(uuid4())},
    ],
)
def test_release_rejects_implicit_consent_or_untrusted_actor(change):
    with pytest.raises(ValidationError):
        ReleaseBuyerPriceCommand(**{**payload(), **change})

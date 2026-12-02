import pytest
from app.platform.events.dispatcher import CommandExecutionError


@pytest.mark.parametrize("value", ["null", "[]", "{}", '{"template":[]}', "not-json"])
def test_malformed_native_source_is_a_closed_integrity_refusal(value):
    from app.modules.membership.infrastructure.native_buyer_price import decode_source

    with pytest.raises(CommandExecutionError, match="NATIVE_PRICE_INTEGRITY_UNKNOWN"):
        decode_source(value)

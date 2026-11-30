from typing import Final

import pytest

from src.models import Money
from src.services.payment_provider import ChargeResult, MockPaymentProviderClient, PaymentProviderError

MONEY: Final[Money] = Money(amount="70.00", currency="USD")


def test_charge_succeeds_for_a_regular_token():
    result: ChargeResult = MockPaymentProviderClient().charge("tok_test_visa", MONEY)

    assert result.succeeded
    assert result.provider_payment_id.startswith("mock_")
    assert result.failure_reason is None


def test_charge_is_declined_for_a_decline_token():
    result: ChargeResult = MockPaymentProviderClient().charge("tok_decline_insufficient_funds", MONEY)

    assert not result.succeeded
    assert result.failure_reason == "card_declined"


def test_charge_raises_for_an_error_token():
    with pytest.raises(PaymentProviderError):
        MockPaymentProviderClient().charge("tok_error_provider_down", MONEY)

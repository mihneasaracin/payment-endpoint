from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.models import Money


def test_money_parses_amount_as_decimal():
    assert Money(amount="70.50", currency="USD").amount == Decimal("70.50")


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        ("-1.00", "USD"),  # negative
        ("1.001", "USD"),  # more than 2 decimal places
        ("1.00", "usd"),  # not an upper case ISO 4217 code
        ("1.00", "US"),
    ],
)
def test_money_rejects_invalid_values(amount: str, currency: str):
    with pytest.raises(ValidationError):
        Money(amount=amount, currency=currency)

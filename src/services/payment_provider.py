from typing import Final
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from src.models import Money


class PaymentProviderError(Exception):
    """The provider could not process the charge, so the card was not charged"""


class ChargeResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    provider_payment_id: str | None = None
    """The provider's reference of the charge"""
    failure_reason: str | None = None
    """Why the charge did not succeed, none when it succeeded"""

    @property
    def succeeded(self) -> bool:
        return self.failure_reason is None


class MockPaymentProviderClient:
    """
    Payment provider stand-in, driven by the card token like a provider's test cards

    - ``tok_decline...``: the card is declined
    - ``tok_error...``: the provider is unavailable
    - any other token: the card is charged
    """

    DECLINE_TOKEN_PREFIX: Final[str] = "tok_decline"
    ERROR_TOKEN_PREFIX: Final[str] = "tok_error"

    def charge(self, provider_token: str, money: Money) -> ChargeResult:
        """
        Charge a card

        :param provider_token: The provider's token of the card
        :param money: Amount to charge
        :return: Whether the card was charged, and if not, why
        :raises PaymentProviderError: When the provider cannot process the charge
        """
        if provider_token.startswith(self.ERROR_TOKEN_PREFIX):
            raise PaymentProviderError("Payment provider is unavailable")

        if provider_token.startswith(self.DECLINE_TOKEN_PREFIX):
            return ChargeResult(failure_reason="card_declined")

        return ChargeResult(provider_payment_id=f"mock_{uuid4().hex}")

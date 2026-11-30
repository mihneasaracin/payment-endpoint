from uuid import UUID

from sqlalchemy import CHAR, ForeignKey, false
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, CreatedAtMixin, IdMixin


class UserPaymentMethod(IdMixin, CreatedAtMixin, Base):
    """
    A payment method the user saved

    ``provider_token`` is the payment provider's token of the card, sent to the provider to charge it.
    The card number is not stored: the provider holds it.
    """

    __tablename__ = "user_payment_methods"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    provider_token: Mapped[str]
    last_four: Mapped[str | None] = mapped_column(CHAR(4))
    is_default: Mapped[bool] = mapped_column(default=False, server_default=false())

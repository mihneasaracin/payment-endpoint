from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, Index, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, IdMixin, TimestampMixin, status_column
from src.models.carts import Cart


class PaymentStatus(StrEnum):
    PENDING = "pending"
    """The payment is saved and the card is being charged"""
    SUCCEEDED = "succeeded"
    """The provider charged the card. The cart is checked out."""
    FAILED = "failed"
    """The provider declined the card or was unavailable, see ``failure_reason``"""


class Payment(IdMixin, TimestampMixin, Base):
    """
    An attempt to pay for a cart with one of the user's payment methods

    A cart can have many attempts: a failed one is kept and the user may retry.
    ``amount`` and ``currency`` are copied from the payment total at the time of the attempt.
    """

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0"),
        CheckConstraint(
            "(status = 'failed') = (failure_reason IS NOT NULL)",
            name="payments_failure_reason_only_when_failed",
        ),
        # At most one pending or succeeded payment per cart, so a cart is never charged twice.
        # Failed attempts are not covered: the user can retry after a decline.
        Index(
            "uq_payments_cart_id_not_failed",
            "cart_id",
            unique=True,
            postgresql_where="status IN ('pending', 'succeeded')",
        ),
    )

    cart_id: Mapped[UUID] = mapped_column(ForeignKey("carts.id"), index=True)
    payment_method_id: Mapped[UUID] = mapped_column(ForeignKey("user_payment_methods.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(CHAR(3))
    status: Mapped[PaymentStatus] = status_column(PaymentStatus, default=PaymentStatus.PENDING)
    provider_payment_id: Mapped[str | None] = mapped_column(unique=True)
    """The provider's reference of the charge"""
    failure_reason: Mapped[str | None]

    cart: Mapped[Cart] = relationship()

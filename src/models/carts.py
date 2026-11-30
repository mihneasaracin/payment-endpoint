from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, CreatedAtMixin, IdMixin, TimestampMixin, status_column


class CartStatus(StrEnum):
    ACTIVE = "active"
    """The user can still add or remove products"""
    CHECKED_OUT = "checked_out"
    """The user paid for this cart"""
    ABANDONED = "abandoned"
    """The user did not pay and started a new cart"""


class Cart(IdMixin, TimestampMixin, Base):
    """A shopping cart. A user can have many carts over time, one active at a time."""

    __tablename__ = "carts"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[CartStatus] = status_column(CartStatus, default=CartStatus.ACTIVE)


class CartItem(IdMixin, CreatedAtMixin, Base):
    """
    A product the user added to a cart

    ``unit_price`` is stored on the row so the price at checkout is stable if the product price changes later.
    """

    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity > 0"),)

    cart_id: Mapped[UUID] = mapped_column(ForeignKey("carts.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))

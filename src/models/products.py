from decimal import Decimal

from sqlalchemy import CHAR, CheckConstraint, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, IdMixin, TimestampMixin


class Product(IdMixin, TimestampMixin, Base):
    """A physical product the shop sells"""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0"),
        CheckConstraint("stock_quantity >= 0"),
    )

    name: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(CHAR(3), server_default="USD")
    stock_quantity: Mapped[int] = mapped_column(server_default="0")

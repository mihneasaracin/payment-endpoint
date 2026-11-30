from decimal import Decimal
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from src.models import CartItem, Money, Product


class PaymentTotalService:
    """
    Stand-in for the shop's existing payment total calculation service

    Sums the cart items at the price stored on each item. Assumes all products of a cart share one currency.
    """

    def get_cart_total(self, session: Session, cart_id: UUID) -> Money | None:
        """
        :param session: Session of the running transaction
        :param cart_id: Cart to total
        :return: How much to pay for the cart, none when the cart has no items
        """
        row: Row[Decimal, str] | None = session.execute(
            select(func.sum(CartItem.quantity * CartItem.unit_price), Product.currency)
            .join(Product, Product.id == CartItem.product_id)
            .where(CartItem.cart_id == cart_id)
            .group_by(Product.currency),
        ).one_or_none()

        return None if row is None else Money(amount=row[0], currency=row[1])

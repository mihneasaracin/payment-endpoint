from uuid import UUID

from sqlalchemy import select

from src.models import Cart
from src.repositories.base import BaseRepository


class CartRepository(BaseRepository):
    def get_user_cart_for_update(self, cart_id: UUID, user_id: UUID) -> Cart | None:
        """
        Load the user's cart and lock its row until the transaction ends

        The lock makes concurrent payment requests for the same cart run one after another.

        :param cart_id: Cart to load
        :param user_id: User the cart must belong to
        :return: The cart, none when it does not exist or belongs to another user
        """
        return self._session.scalar(
            select(Cart).where(Cart.id == cart_id, Cart.user_id == user_id).with_for_update(),
        )

from uuid import UUID

from sqlalchemy import Select, select

from src.models import UserPaymentMethod
from src.repositories.base import BaseRepository


class PaymentMethodRepository(BaseRepository):
    def get_user_payment_method(self, user_id: UUID, payment_method_id: UUID | None) -> UserPaymentMethod | None:
        """
        Find the payment method of the user to charge

        :param user_id: User the payment method must belong to
        :param payment_method_id: Payment method to use, the user's default one when omitted
        :return: The payment method, none when the user has no such payment method
        """
        query: Select[UserPaymentMethod] = select(UserPaymentMethod).where(UserPaymentMethod.user_id == user_id)

        if payment_method_id is None:
            # The base schema does not stop a user from having several defaults: take the newest
            query = query.where(UserPaymentMethod.is_default).order_by(UserPaymentMethod.created_at.desc())
        else:
            query = query.where(UserPaymentMethod.id == payment_method_id)

        return self._session.scalar(query.limit(1))

from uuid import UUID

from sqlalchemy import exists, select

from src.models import Payment, PaymentStatus
from src.repositories.base import BaseRepository


class PaymentRepository(BaseRepository):
    def add(self, payment: Payment) -> Payment:
        self._session.add(payment)
        return payment

    def get(self, payment_id: UUID) -> Payment:
        return self._session.get_one(Payment, payment_id)

    def has_pending_payment(self, cart_id: UUID) -> bool:
        return self._session.scalar(
            select(exists().where(Payment.cart_id == cart_id, Payment.status == PaymentStatus.PENDING)),
        )

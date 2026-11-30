import pytest
from sqlalchemy.exc import IntegrityError

from src.models import Payment, PaymentStatus


def make_payment(cart, payment_method, status: PaymentStatus, failure_reason: str | None = None) -> Payment:
    return Payment(
        cart_id=cart.id,
        payment_method_id=payment_method.id,
        amount="70.00",
        currency="USD",
        status=status,
        failure_reason=failure_reason,
    )


def test_cart_cannot_have_two_pending_payments(db_session, cart, payment_method):
    db_session.add(make_payment(cart, payment_method, PaymentStatus.PENDING))
    db_session.commit()

    db_session.add(make_payment(cart, payment_method, PaymentStatus.PENDING))
    with pytest.raises(IntegrityError, match="uq_payments_cart_id_not_failed"):
        db_session.commit()


def test_cart_can_have_failed_payments_next_to_a_pending_one(db_session, cart, payment_method):
    db_session.add_all(
        [
            make_payment(cart, payment_method, PaymentStatus.FAILED, failure_reason="card_declined"),
            make_payment(cart, payment_method, PaymentStatus.FAILED, failure_reason="card_declined"),
            make_payment(cart, payment_method, PaymentStatus.PENDING),
        ]
    )

    db_session.commit()


def test_failed_payment_requires_a_failure_reason(db_session, cart, payment_method):
    db_session.add(make_payment(cart, payment_method, PaymentStatus.FAILED))

    with pytest.raises(IntegrityError, match="payments_failure_reason_only_when_failed"):
        db_session.commit()

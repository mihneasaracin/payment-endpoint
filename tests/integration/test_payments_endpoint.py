from datetime import datetime
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.test import TestResponse

from src.models import Cart, CartStatus, Money, Payment, PaymentStatus, User, UserPaymentMethod


def get_payments(db_session: Session, cart: Cart) -> list[Payment]:
    return list(db_session.scalars(select(Payment).where(Payment.cart_id == cart.id).order_by(Payment.created_at)))


def test_successful_payment_checks_out_the_cart(app, pay, db_session, user, cart, payment_method, mocker):
    charge_spy: MagicMock = mocker.spy(app.container.payment_provider_client(), "charge")

    response: TestResponse = pay(cart.id, user.id)

    assert response.status_code == 201
    [payment] = get_payments(db_session, cart)
    response_payment: dict[str, Any] = response.json
    assert datetime.fromisoformat(response_payment.pop("created_at")) == payment.created_at
    assert response_payment == {
        "id": str(payment.id),
        "cart_id": str(cart.id),
        "payment_method_id": str(payment_method.id),
        "amount": "70.00",
        "currency": "USD",
        "status": "succeeded",
        "failure_reason": None,
    }
    assert payment.provider_payment_id.startswith("mock_")
    charge_spy.assert_called_once_with("tok_test_visa", Money(amount="70.00", currency="USD"))

    db_session.refresh(cart)
    assert cart.status == CartStatus.CHECKED_OUT


def test_declined_payment_keeps_the_cart_active(pay, db_session, user, cart, make_payment_method):
    make_payment_method(user, provider_token="tok_decline_insufficient_funds")

    response: TestResponse = pay(cart.id, user.id)

    assert response.status_code == 402
    assert response.json["status"] == "failed"
    assert response.json["failure_reason"] == "card_declined"

    db_session.refresh(cart)
    assert cart.status == CartStatus.ACTIVE


def test_retry_with_another_card_after_a_decline(pay, db_session, user, cart, make_payment_method):
    make_payment_method(user, provider_token="tok_decline_insufficient_funds")
    other_card: UserPaymentMethod = make_payment_method(user, provider_token="tok_test_mastercard", is_default=False)

    declined: TestResponse = pay(cart.id, user.id)
    retried: TestResponse = pay(cart.id, user.id, json={"payment_method_id": str(other_card.id)})

    assert declined.status_code == 402
    assert retried.status_code == 201
    assert retried.json["payment_method_id"] == str(other_card.id)
    assert [payment.status for payment in get_payments(db_session, cart)] == [
        PaymentStatus.FAILED,
        PaymentStatus.SUCCEEDED,
    ]


def test_provider_unavailable_fails_the_payment_and_allows_a_retry(pay, db_session, user, cart, make_payment_method):
    payment_method: UserPaymentMethod = make_payment_method(user, provider_token="tok_error_provider_down")

    response: TestResponse = pay(cart.id, user.id)

    assert response.status_code == 502
    assert response.json["code"] == "payments.provider_unavailable"
    [payment] = get_payments(db_session, cart)
    assert payment.status == PaymentStatus.FAILED
    assert payment.failure_reason == "provider_unavailable"
    db_session.refresh(cart)
    assert cart.status == CartStatus.ACTIVE

    # The provider is back: the same card is charged
    payment_method.provider_token = "tok_test_visa"
    db_session.commit()
    assert pay(cart.id, user.id).status_code == 201


@pytest.mark.usefixtures("payment_method")
def test_payment_method_of_another_user_is_rejected(pay, user, cart, make_user, make_payment_method):
    other_users_card: UserPaymentMethod = make_payment_method(make_user())

    response: TestResponse = pay(cart.id, user.id, json={"payment_method_id": str(other_users_card.id)})

    assert response.status_code == 422
    assert response.json["code"] == "payments.payment_method_not_found"


def test_user_without_default_payment_method_is_rejected(pay, user, cart, make_payment_method):
    make_payment_method(user, is_default=False)

    response: TestResponse = pay(cart.id, user.id)

    assert response.status_code == 422
    assert response.json["code"] == "payments.payment_method_not_found"


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "alice"}], ids=["missing", "not_a_uuid"])
def test_invalid_user_header_is_rejected(client, cart, headers):
    response = client.post(f"/v1/carts/{cart.id}/payments", headers=headers)

    assert response.status_code == 401
    assert response.json["code"] == "authentication.user_id_invalid"


@pytest.mark.usefixtures("payment_method")
def test_unknown_cart_is_not_found(pay, user):
    response: TestResponse = pay(uuid4(), user.id)

    assert response.status_code == 404
    assert response.json["code"] == "payments.cart_not_found"


def test_cart_of_another_user_is_not_found(pay, cart, make_user, make_payment_method):
    other_user: User = make_user()
    make_payment_method(other_user)

    response: TestResponse = pay(cart.id, other_user.id)

    assert response.status_code == 404
    assert response.json["code"] == "payments.cart_not_found"


@pytest.mark.usefixtures("payment_method")
def test_paid_cart_cannot_be_paid_again(pay, db_session, user, cart):
    first: TestResponse = pay(cart.id, user.id)
    second: TestResponse = pay(cart.id, user.id)

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json["code"] == "payments.cart_not_active"
    assert len(get_payments(db_session, cart)) == 1


def test_cart_with_a_pending_payment_cannot_be_paid(pay, db_session, user, cart, payment_method):
    db_session.add(Payment(cart_id=cart.id, payment_method_id=payment_method.id, amount="70.00", currency="USD"))
    db_session.commit()

    response: TestResponse = pay(cart.id, user.id)

    assert response.status_code == 409
    assert response.json["code"] == "payments.payment_in_progress"


@pytest.mark.usefixtures("payment_method")
def test_empty_cart_has_nothing_to_pay(pay, user, make_cart):
    empty_cart: Cart = make_cart(user, items=[])

    response: TestResponse = pay(empty_cart.id, user.id)

    assert response.status_code == 422
    assert response.json["code"] == "payments.nothing_to_pay"


@pytest.mark.usefixtures("payment_method")
def test_invalid_body_is_rejected(pay, user, cart):
    response: TestResponse = pay(cart.id, user.id, json={"payment_method_id": "not-a-uuid", "amount": "1.00"})

    assert response.status_code == 422
    assert response.json["code"] == "validation_failed"
    assert {(error["loc"][0], error["type"]) for error in response.json["errors"]} == {
        ("payment_method_id", "uuid_parsing"),
        ("amount", "extra_forbidden"),
    }


def test_unknown_url_is_not_found(client):
    response = client.post("/v1/carts/not-a-uuid/payments")

    assert response.status_code == 404
    assert response.json["code"] == "http.not_found"

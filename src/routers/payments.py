from http import HTTPStatus
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from flask import Blueprint

from src.dependencies import Container
from src.models import Payment, PaymentStatus
from src.routers.utils import get_current_user_id, parse_request_body
from src.schemas import PaymentCreate, PaymentRead
from src.services.payments import PaymentService

router: Blueprint = Blueprint("payments", __name__)


@router.post("/carts/<uuid:cart_id>/payments")
@inject
def start_payment(cart_id: UUID, payment_service: PaymentService = Provide[Container.payment_service]):
    """
    Pay for the cart with the user's card

    Responds 201 when the card was charged and 402 when it was declined, both with the payment.
    """
    user_id: UUID = get_current_user_id()
    payment_create: PaymentCreate = parse_request_body(PaymentCreate)

    payment: Payment = payment_service.start_payment(
        user_id=user_id,
        cart_id=cart_id,
        payment_method_id=payment_create.payment_method_id,
    )

    status: HTTPStatus = (
        HTTPStatus.CREATED if payment.status == PaymentStatus.SUCCEEDED else HTTPStatus.PAYMENT_REQUIRED
    )
    return PaymentRead.model_validate(payment).model_dump(mode="json"), status

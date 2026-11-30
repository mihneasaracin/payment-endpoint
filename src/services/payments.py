from typing import Final
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from src.exceptions import HTTPStructException
from src.models import Cart, CartStatus, Money, Payment, PaymentStatus, UserPaymentMethod
from src.repositories import CartRepository, PaymentMethodRepository, PaymentRepository
from src.services.payment_provider import ChargeResult, MockPaymentProviderClient, PaymentProviderError
from src.services.payment_totals import PaymentTotalService


class CartNotFoundError(HTTPStructException):
    code = "payments.cart_not_found"
    description = "The user has no such cart"
    status = 404


class CartNotActiveError(HTTPStructException):
    code = "payments.cart_not_active"
    description = "The cart is already paid or abandoned"
    status = 409


class PaymentInProgressError(HTTPStructException):
    code = "payments.payment_in_progress"
    description = "A payment for the cart is already in progress"
    status = 409


class PaymentMethodNotFoundError(HTTPStructException):
    code = "payments.payment_method_not_found"
    description = "The user has no such payment method, or no default one"
    status = 422


class NothingToPayError(HTTPStructException):
    code = "payments.nothing_to_pay"
    description = "The cart has nothing to pay"
    status = 422


class PaymentProviderUnavailableError(HTTPStructException):
    code = "payments.provider_unavailable"
    description = "The payment provider is unavailable, the card was not charged. Please try again."
    status = 502


class PaymentService:
    PROVIDER_UNAVAILABLE_REASON: Final[str] = "provider_unavailable"

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        payment_provider_client: MockPaymentProviderClient,
        payment_total_service: PaymentTotalService,
    ):
        self._session_factory: sessionmaker[Session] = session_factory
        self._payment_provider_client: MockPaymentProviderClient = payment_provider_client
        self._payment_total_service: PaymentTotalService = payment_total_service

    def start_payment(self, user_id: UUID, cart_id: UUID, payment_method_id: UUID | None = None) -> Payment:
        """
        Charge the user's card for the cart

        Runs in two transactions with the charge in between. The pending payment is committed before the card is
        charged, so a charge is never left without a record. No transaction is open while the provider is called.

        :param user_id: User who pays
        :param cart_id: Cart to pay for
        :param payment_method_id: Payment method to charge, the user's default one when omitted
        :return: The payment, succeeded or failed (declined)
        :raises PaymentProviderUnavailableError: When the provider is unavailable, the payment is then failed
        """
        payment, provider_token = self._create_pending_payment(user_id, cart_id, payment_method_id)

        try:
            charge_result: ChargeResult = self._payment_provider_client.charge(
                provider_token,
                Money(amount=payment.amount, currency=payment.currency),
            )
        except PaymentProviderError as exc:
            self._record_charge_result(payment.id, ChargeResult(failure_reason=self.PROVIDER_UNAVAILABLE_REASON))
            raise PaymentProviderUnavailableError from exc

        return self._record_charge_result(payment.id, charge_result)

    def _create_pending_payment(
        self,
        user_id: UUID,
        cart_id: UUID,
        payment_method_id: UUID | None,
    ) -> tuple[Payment, str]:
        """
        Check the cart can be paid and save a pending payment for it

        :return: The pending payment and the provider token of the card to charge
        """
        with self._session_factory.begin() as session:
            cart: Cart | None = CartRepository(session).get_user_cart_for_update(cart_id=cart_id, user_id=user_id)
            if cart is None:
                raise CartNotFoundError
            if cart.status != CartStatus.ACTIVE:
                raise CartNotActiveError

            payment_repository: PaymentRepository = PaymentRepository(session)
            if payment_repository.has_pending_payment(cart_id):
                raise PaymentInProgressError

            payment_method: UserPaymentMethod | None = PaymentMethodRepository(session).get_user_payment_method(
                user_id, payment_method_id
            )
            if payment_method is None:
                raise PaymentMethodNotFoundError

            total: Money | None = self._payment_total_service.get_cart_total(session, cart_id)
            if total is None or total.amount == 0:
                raise NothingToPayError

            payment: Payment = payment_repository.add(
                Payment(
                    cart_id=cart_id,
                    payment_method_id=payment_method.id,
                    amount=total.amount,
                    currency=total.currency,
                    status=PaymentStatus.PENDING,
                ),
            )

        return payment, payment_method.provider_token

    def _record_charge_result(self, payment_id: UUID, charge_result: ChargeResult) -> Payment:
        """
        Save the outcome of the charge. On success the cart is checked out, otherwise it stays active for a retry.

        :return: The payment with its final status
        """
        with self._session_factory.begin() as session:
            payment: Payment = PaymentRepository(session).get(payment_id)
            payment.status = PaymentStatus.SUCCEEDED if charge_result.succeeded else PaymentStatus.FAILED
            payment.provider_payment_id = charge_result.provider_payment_id
            payment.failure_reason = charge_result.failure_reason

            if charge_result.succeeded:
                payment.cart.status = CartStatus.CHECKED_OUT

        return payment

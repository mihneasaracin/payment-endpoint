from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from src.models import PaymentStatus
from src.schemas.base import BaseSchema


class PaymentCreate(BaseSchema):
    payment_method_id: UUID | None = Field(
        default=None,
        description="Payment method of the user to charge, the user's default one when omitted",
    )


class PaymentRead(BaseSchema):
    id: UUID
    cart_id: UUID
    payment_method_id: UUID
    amount: Decimal = Field(description="Serialized as a string, e.g. '70.00', to keep it exact")
    currency: str
    status: PaymentStatus
    failure_reason: str | None
    created_at: datetime

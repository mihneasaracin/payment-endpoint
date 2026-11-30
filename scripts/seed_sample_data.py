"""
Load the sample data of the base schema into the database of the settings (``APP__DATABASE__DSN``)

Does nothing when the sample data is already there, so a paid cart stays paid.
Run it from the project root: ``python -m scripts.seed_sample_data``.
"""

import logging
from decimal import Decimal
from typing import Final
from uuid import UUID

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from src.dependencies import create_database_engine
from src.models import Base, Cart, CartItem, CartStatus, Product, User, UserPaymentMethod
from src.settings import DatabaseSettings

ALICE_ID: Final[UUID] = UUID("11111111-1111-1111-1111-111111111111")
BOB_ID: Final[UUID] = UUID("22222222-2222-2222-2222-222222222222")
KETTLE_ID: Final[UUID] = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
BLANKET_ID: Final[UUID] = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
MUG_ID: Final[UUID] = UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
ALICE_CART_ID: Final[UUID] = UUID("c1c1c1c1-c1c1-c1c1-c1c1-c1c1c1c1c1c1")
ALICE_VISA_ID: Final[UUID] = UUID("11111111-2222-3333-4444-555555555555")
ALICE_NO_FUNDS_CARD_ID: Final[UUID] = UUID("11111111-2222-3333-4444-666666666666")


def sample_data() -> list[list[Base]]:
    """
    Alice with an active cart worth 70.00 USD, Bob, and three products

    Alice has two saved cards: a Visa, her default, which the mock provider charges, and a card without enough
    funds, which it declines (its token starts with ``tok_decline``).

    :return: Groups of rows, each group refers only to rows of the groups before it
    """
    return [
        [
            User(id=ALICE_ID, email="alice@example.com", name="Alice"),
            User(id=BOB_ID, email="bob@example.com", name="Bob"),
            Product(id=KETTLE_ID, name="Blue Kettle", price=Decimal("45.00"), currency="USD", stock_quantity=10),
            Product(id=BLANKET_ID, name="Wool Blanket", price=Decimal("89.99"), currency="USD", stock_quantity=5),
            Product(id=MUG_ID, name="Ceramic Mug", price=Decimal("12.50"), currency="USD", stock_quantity=100),
        ],
        [
            Cart(id=ALICE_CART_ID, user_id=ALICE_ID, status=CartStatus.ACTIVE),
            UserPaymentMethod(
                id=ALICE_VISA_ID,
                user_id=ALICE_ID,
                provider_token="tok_test_alice_visa",
                last_four="4242",
                is_default=True,
            ),
            UserPaymentMethod(
                id=ALICE_NO_FUNDS_CARD_ID,
                user_id=ALICE_ID,
                provider_token="tok_decline_insufficient_funds",
                last_four="9995",
                is_default=False,
            ),
        ],
        [
            CartItem(cart_id=ALICE_CART_ID, product_id=KETTLE_ID, quantity=1, unit_price=Decimal("45.00")),
            CartItem(cart_id=ALICE_CART_ID, product_id=MUG_ID, quantity=2, unit_price=Decimal("12.50")),
        ],
    ]


def seed_sample_data(session: Session) -> bool:
    """:return: Whether the sample data was added, false when it was already there"""
    if session.get(User, ALICE_ID) is not None:
        return False

    for rows in sample_data():
        session.add_all(rows)
        # The models have no relationships, so the session does not order the inserts by foreign key itself
        session.flush()

    return True


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    engine: Engine = create_database_engine(DatabaseSettings())
    with Session(engine) as session, session.begin():
        added: bool = seed_sample_data(session)
    engine.dispose()

    logging.info("Sample data loaded" if added else "Sample data already loaded, nothing to do")

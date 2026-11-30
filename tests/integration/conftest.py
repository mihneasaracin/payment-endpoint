from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from dependency_injector import providers
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import URL, Engine, create_engine, make_url, text
from sqlalchemy.orm import Session
from werkzeug.test import TestResponse

from src.main import app as flask_app
from src.models import Cart, CartItem, CartStatus, Product, User, UserPaymentMethod
from src.settings import DatabaseSettings


@pytest.fixture(scope="session")
def database_settings() -> Iterator[DatabaseSettings]:
    """Settings of a database created for this test run, dropped at the end"""
    base_url: URL = make_url(str(DatabaseSettings().dsn))
    test_database_name: str = f"payments_integration_tests_{datetime.now(UTC):%Y%m%d_%H%M%S}"

    admin_engine: Engine = create_engine(base_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{test_database_name}"'))

    yield DatabaseSettings(dsn=base_url.set(database=test_database_name).render_as_string(hide_password=False))

    with admin_engine.connect() as connection:
        connection.execute(text(f'DROP DATABASE "{test_database_name}" WITH (FORCE)'))
    admin_engine.dispose()


@pytest.fixture(scope="session")
def app(database_settings: DatabaseSettings) -> Iterator[Flask]:
    """The application, connected to the test database"""
    with flask_app.container.database_settings.override(providers.Object(database_settings)):
        yield flask_app

        flask_app.container.engine().dispose()


@pytest.fixture(scope="session")
def engine(app: Flask) -> Engine:
    return app.container.engine()


@pytest.fixture(scope="session")
def alembic_config(engine: Engine) -> Iterator[Config]:
    """Alembic configuration that runs on the test database"""
    config: Config = Config("alembic.ini")

    with engine.connect() as connection:
        config.attributes["connection"] = connection
        yield config


@pytest.fixture(scope="session", autouse=True)
def migrated_database(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")


@pytest.fixture(autouse=True)
def clean_tables(engine: Engine) -> Iterator[None]:
    yield

    with engine.begin() as connection:
        connection.execute(text("TRUNCATE users, products, carts, cart_items, user_payment_methods, payments CASCADE"))


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def db_session(app: Flask) -> Iterator[Session]:
    """Session to arrange and check database state. Call ``refresh`` to see what a request changed."""
    with app.container.session_factory()() as session:
        yield session


@pytest.fixture
def make_user(db_session: Session) -> Callable[..., User]:
    def make() -> User:
        user: User = User(email=f"{uuid4().hex}@example.com", name="Test User")
        db_session.add(user)
        db_session.commit()
        return user

    return make


@pytest.fixture
def make_cart(db_session: Session) -> Callable[..., Cart]:
    def make(
        user: User,
        items: list[tuple[str, int]] = (("45.00", 1), ("12.50", 2)),
        status: CartStatus = CartStatus.ACTIVE,
    ) -> Cart:
        """:param items: Unit price and quantity of each item. The default ones total 70.00 USD."""
        cart: Cart = Cart(user_id=user.id, status=status)
        db_session.add(cart)
        db_session.flush()

        for unit_price, quantity in items:
            product: Product = Product(
                name="Test Product", price=Decimal(unit_price), currency="USD", stock_quantity=10
            )
            db_session.add(product)
            db_session.flush()
            db_session.add(
                CartItem(cart_id=cart.id, product_id=product.id, quantity=quantity, unit_price=product.price),
            )

        db_session.commit()
        return cart

    return make


@pytest.fixture
def make_payment_method(db_session: Session) -> Callable[..., UserPaymentMethod]:
    def make(user: User, provider_token: str = "tok_test_visa", is_default: bool = True) -> UserPaymentMethod:
        payment_method: UserPaymentMethod = UserPaymentMethod(
            user_id=user.id,
            provider_token=provider_token,
            last_four="4242",
            is_default=is_default,
        )
        db_session.add(payment_method)
        db_session.commit()
        return payment_method

    return make


@pytest.fixture
def user(make_user: Callable[..., User]) -> User:
    return make_user()


@pytest.fixture
def cart(make_cart: Callable[..., Cart], user: User) -> Cart:
    return make_cart(user)


@pytest.fixture
def payment_method(make_payment_method: Callable[..., UserPaymentMethod], user: User) -> UserPaymentMethod:
    """The user's default card, which the provider charges"""
    return make_payment_method(user)


@pytest.fixture
def pay(client: FlaskClient) -> Callable[..., TestResponse]:
    """Call the endpoint as the given user"""

    def post(cart_id: UUID, user_id: UUID, json: dict | None = None) -> TestResponse:
        return client.post(f"/v1/carts/{cart_id}/payments", headers={"X-User-Id": str(user_id)}, json=json)

    return post

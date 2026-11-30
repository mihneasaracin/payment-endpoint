from dependency_injector import containers, providers
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.services.payment_provider import MockPaymentProviderClient
from src.services.payment_totals import PaymentTotalService
from src.services.payments import PaymentService
from src.settings import DatabaseSettings


def create_database_engine(database_settings: DatabaseSettings) -> Engine:
    return create_engine(str(database_settings.dsn))


class Container(containers.DeclarativeContainer):
    """
    Builds the application's objects and the objects they depend on

    Every provider is a singleton: one instance for the whole process. Views get them with
    ``@inject`` and ``Provide[Container.<provider>]``, tests swap them with ``<provider>.override(...)``.
    """

    wiring_config: containers.WiringConfiguration = containers.WiringConfiguration(modules=["src.routers.payments"])

    database_settings: providers.Singleton[DatabaseSettings] = providers.Singleton(DatabaseSettings)
    engine: providers.Singleton[Engine] = providers.Singleton(create_database_engine, database_settings)
    # Objects stay readable after commit: the payment service returns them from finished transactions
    session_factory: providers.Singleton[sessionmaker[Session]] = providers.Singleton(
        sessionmaker, engine, expire_on_commit=False
    )

    payment_provider_client: providers.Singleton[MockPaymentProviderClient] = providers.Singleton(
        MockPaymentProviderClient
    )
    payment_total_service: providers.Singleton[PaymentTotalService] = providers.Singleton(PaymentTotalService)
    payment_service: providers.Singleton[PaymentService] = providers.Singleton(
        PaymentService,
        session_factory=session_factory,
        payment_provider_client=payment_provider_client,
        payment_total_service=payment_total_service,
    )

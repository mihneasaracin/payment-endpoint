from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import Engine

from src.dependencies import create_database_engine
from src.models import Base
from src.settings import DatabaseSettings

fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def run_migrations(**options: Any) -> None:
    context.configure(target_metadata=Base.metadata, **options)

    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    # Render the migrations as SQL (alembic upgrade head --sql) without a database connection
    run_migrations(url=str(DatabaseSettings().dsn), literal_binds=True)
elif connection := context.config.attributes.get("connection"):
    # The tests pass their own connection
    run_migrations(connection=connection)
else:
    engine: Engine = create_database_engine(DatabaseSettings())
    with engine.connect() as connection:
        run_migrations(connection=connection)
    engine.dispose()

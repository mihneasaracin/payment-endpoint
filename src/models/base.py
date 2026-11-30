from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, Enum, func
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedColumn, mapped_column


class Base(DeclarativeBase):
    """
    Base of the ORM models. The models are the source of truth of the schema.

    Alembic generates the migrations from them: ``alembic revision --autogenerate -m "..."``.
    """


class IdMixin:
    # sort_order: the first column of the table, before the model's own columns
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid(), sort_order=-1)


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TimestampMixin(CreatedAtMixin):
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


def status_column[StatusT: StrEnum](enum_cls: type[StatusT], default: StatusT) -> MappedColumn[StatusT]:
    """
    A ``status`` column: text with a CHECK constraint on the enum values

    Stores the values (``"pending"``) rather than SQLAlchemy's default, the member names (``"PENDING"``).

    :param enum_cls: Enum of the allowed values
    :param default: Status of a new row
    """
    column_type: Enum = Enum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
    )
    return mapped_column(column_type, default=default, server_default=default)

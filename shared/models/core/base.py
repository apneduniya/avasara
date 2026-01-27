from typing import ClassVar
from pydantic import BaseModel, Field, ConfigDict

import sqlalchemy as sa
from sqlalchemy import Column, DateTime, BigInteger, MetaData
from sqlalchemy.orm import declarative_base, Mapped, mapped_column

from shared.constants.timestamp import UTCDateTime, utc_now

POSTGRES_INDEXES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
meta = MetaData(naming_convention=POSTGRES_INDEXES_NAMING_CONVENTION)
Base = declarative_base(metadata=meta) # pyright: ignore[reportAny]


class BaseOrm(Base): # pyright: ignore[reportAny]
    """
    Provides primary key column, created and updated timestamps
    """
    __abstract__: ClassVar[bool] = True
    __table_args__: ClassVar[dict[str, bool]] = {"extend_existing": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    created_at: Mapped[UTCDateTime] = mapped_column(DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False)
    updated_at: Mapped[UTCDateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=utc_now,
        server_default=sa.text("CURRENT_TIMESTAMP"),
    )


class BaseSchema(BaseModel):
    """
    Provides base schema for all models
    """
    __orm__: ClassVar[type | None] = None
    __transient_fields__: ClassVar[list[str]] = ["id", "created_at", "updated_at"]

    model_config: ClassVar[ConfigDict] = ConfigDict(from_attributes=True)

    id: int | None = Field(default=None)
    created_at: UTCDateTime | None = Field(default_factory=utc_now)
    updated_at: UTCDateTime | None = Field(default_factory=utc_now)


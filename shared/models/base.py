from datetime import datetime
from typing import Optional

import sqlalchemy as sa
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, BigInteger, MetaData
from sqlalchemy.orm import declarative_base

POSTGRES_INDEXES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
meta = MetaData(naming_convention=POSTGRES_INDEXES_NAMING_CONVENTION)
Base = declarative_base(metadata=meta)


class BaseOrm(Base):
    __abstract__ = True
    __table_args__ = {"extend_existing": True}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=datetime.utcnow(),
        server_default=sa.text("CURRENT_TIMESTAMP"),
    )


class BaseSchema(BaseModel):
    __orm__ = None
    __transient_fields__ = ["id", "created_at", "updated_at"]

    class Config:
        from_attributes = True

    id: Optional[int] = Field(default=None)
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

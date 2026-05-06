from typing import ClassVar

from sqlalchemy import Column, DateTime, ForeignKey, Index, String, Text, UniqueConstraint

from shared.models.core.base import BaseOrm


class UserPokeCredentialOrm(BaseOrm):
    __tablename__ = "user_poke_credentials"

    user_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    encrypted_api_key = Column(Text, nullable=False)
    key_hint = Column(String, nullable=False)
    status = Column(String, nullable=False, default="active")
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)

    __table_args__: ClassVar[tuple[UniqueConstraint, Index, Index]] = (
        UniqueConstraint("user_id", name="uq_user_poke_credentials_user_id"),
        Index("ix_user_poke_credentials_user_id", "user_id"),
        Index("ix_user_poke_credentials_status", "status"),
    )

import sqlalchemy as sa
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.dialects.postgresql import UUID

from models.base import BaseOrm


class InviteCodeOrm(BaseOrm):
    __tablename__ = "invite_codes"
    
    id = Column(UUID(as_uuid=False), primary_key=True, server_default=sa.text("gen_random_uuid()"), nullable=False)
    code_hash = Column(Text, nullable=False, unique=True, index=True)
    raw_code = Column(Text, nullable=True)
    email = Column(String, nullable=True, index=True)
    created_by_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    max_uses = Column(Integer, nullable=False, default=1)
    used_count = Column(Integer, nullable=False, default=0)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    code_metadata = Column(JSON, nullable=False, server_default=sa.text("'{}'::jsonb"))
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        Index("ix_invite_codes_code_hash", "code_hash"),
        Index("ix_invite_codes_email", "email"),
        Index("ix_invite_codes_created_by_id", "created_by_id"),
        Index("ix_invite_codes_expires_at", "expires_at"),
    )

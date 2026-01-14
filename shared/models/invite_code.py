from typing import ClassVar
from datetime import datetime

from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from shared.models.core.base import BaseOrm


class InviteCodeOrm(BaseOrm):
    """
    ORM model for invite codes.
    
    Stores invite codes with metadata including:
    - Code hash for secure lookup
    - Optional raw code for display
    - Email restriction (optional)
    - Usage limits and tracking
    - Expiration and revocation
    """
    __tablename__ = "invite_codes"
    
    # Override id to use UUID instead of BigInteger
    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=sa.text("gen_random_uuid()"), nullable=False)
    
    # Code storage - hash for lookup, optional raw code
    code_hash = Column(Text, nullable=False, unique=True, index=True)
    raw_code = Column(Text, nullable=True)  # Optional: can skip storing this for security
    
    # Restrictions
    email = Column(String, nullable=True, index=True)  # Optional: restrict to specific email
    
    # Creator reference (Better Auth user table)
    created_by_id = Column(String, ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Usage tracking
    max_uses = Column(Integer, nullable=False, default=1)
    used_count = Column(Integer, nullable=False, default=0)
    
    # Timestamps
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Metadata storage (renamed from 'metadata' to avoid SQLAlchemy reserved name conflict)
    code_metadata = Column(JSON, nullable=False, server_default=sa.text("'{}'::jsonb"))
    
    # Track last usage
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__: ClassVar[tuple[sa.Index, sa.Index, sa.Index, sa.Index]] = (
        Index("ix_invite_codes_code_hash", "code_hash"),
        Index("ix_invite_codes_email", "email"),
        Index("ix_invite_codes_created_by_id", "created_by_id"),
        Index("ix_invite_codes_expires_at", "expires_at"),
    )

import typing as t
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.models.core.base import BaseSchema
from app.models.repository.invite_code import InviteCodeOrm


class InviteCodeSchema(BaseSchema):
    """
    Schema for invite code data.
    """
    __orm__ = InviteCodeOrm
    
    id: t.Optional[str] = Field(default=None, read_only=True)  # UUID as string
    code_hash: str
    raw_code: t.Optional[str] = None
    email: t.Optional[str] = None
    created_by_id: str
    max_uses: int = Field(default=1, ge=1)
    used_count: int = Field(default=0, ge=0)
    expires_at: t.Optional[datetime] = None
    revoked_at: t.Optional[datetime] = None
    metadata: t.Dict[str, t.Any] = Field(default_factory=dict)
    last_used_at: t.Optional[datetime] = None
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v: t.Optional[str]) -> t.Optional[str]:
        """Validate email format if provided."""
        if v is not None and v.strip():
            # Basic email validation
            if '@' not in v or '.' not in v.split('@')[1]:
                raise ValueError("Invalid email format")
        return v.strip() if v else None
    
    def to_orm(self) -> InviteCodeOrm:
        """Convert schema to ORM model."""
        orm = InviteCodeOrm()
        
        if self.id:
            orm.id = self.id
        
        orm.code_hash = self.code_hash
        orm.raw_code = self.raw_code
        orm.email = self.email
        orm.created_by_id = self.created_by_id
        orm.max_uses = self.max_uses
        orm.used_count = self.used_count
        orm.expires_at = self.expires_at
        orm.revoked_at = self.revoked_at
        orm.code_metadata = self.metadata or {}
        orm.last_used_at = self.last_used_at
        
        return orm
    
    @classmethod
    def from_orm_entity(cls, orm: InviteCodeOrm) -> "InviteCodeSchema":
        """Create schema from ORM entity."""
        return cls(
            id=str(orm.id) if orm.id else None,
            created_at=orm.created_at,
            updated_at=orm.updated_at,
            code_hash=orm.code_hash,
            raw_code=orm.raw_code,
            email=orm.email,
            created_by_id=orm.created_by_id,
            max_uses=orm.max_uses,
            used_count=orm.used_count,
            expires_at=orm.expires_at,
            revoked_at=orm.revoked_at,
            metadata=orm.code_metadata or {},
            last_used_at=orm.last_used_at,
        )


class CreateInviteCodeRequest(BaseModel):
    """
    Request schema for creating an invite code.
    """
    email: t.Optional[str] = None
    max_uses: int = Field(default=1, ge=1, le=1000)
    expires_at: t.Optional[datetime] = None
    metadata: t.Dict[str, t.Any] = Field(default_factory=dict)
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v: t.Optional[str]) -> t.Optional[str]:
        """Validate email format if provided."""
        if v is not None and v.strip():
            if '@' not in v or '.' not in v.split('@')[1]:
                raise ValueError("Invalid email format")
        return v.strip() if v else None


class ValidateInviteCodeRequest(BaseModel):
    """
    Request schema for validating or redeeming an invite code.
    """
    code: str
    email: t.Optional[str] = None  # Optional: if code is email-restricted, provide email


class RedeemInviteCodeRequest(BaseModel):
    """
    Request schema for redeeming an invite code.
    Same as ValidateInviteCodeRequest, but semantically different.
    """
    code: str
    email: t.Optional[str] = None  # Optional: if code is email-restricted, provide email


class InviteCodeResponse(BaseModel):
    """
    Response schema for invite code operations.
    """
    code: str  # The actual invite code to share
    expires_at: t.Optional[datetime] = None
    max_uses: int
    email: t.Optional[str] = None
    metadata: t.Dict[str, t.Any] = Field(default_factory=dict)

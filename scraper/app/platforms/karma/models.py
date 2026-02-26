from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field

class KarmaCommunity(BaseModel):
    uid: Optional[str] = None
    name: Optional[str] = None
    slug: Optional[str] = None
    imageUrl: Optional[str] = None

class KarmaSocialLinks(BaseModel):
    grantsSite: Optional[str] = None
    twitter: Optional[str] = None
    website: Optional[str] = None
    discord: Optional[str] = None
    orgWebsite: Optional[str] = None
    blog: Optional[str] = None
    forum: Optional[str] = None
    telegram: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None

class KarmaMetadata(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    shortDescription: Optional[str] = None
    logoImg: Optional[str] = None
    bannerImg: Optional[str] = None
    status: Optional[str] = None
    startsAt: Optional[str] = None
    endsAt: Optional[str] = None
    categories: Optional[List[str]] = None
    ecosystems: Optional[List[str]] = None
    networks: Optional[List[str]] = None
    grantTypes: Optional[List[str]] = None
    organizations: Optional[List[str]] = None
    minGrantSize: Optional[float] = None
    maxGrantSize: Optional[float] = None
    programBudget: Optional[str] = None
    amountDistributedToDate: Optional[str] = None
    grantsToDate: Optional[int] = None
    website: Optional[str] = None
    projectTwitter: Optional[str] = None
    socialLinks: Optional[KarmaSocialLinks] = None
    communityRef: Optional[List[str]] = None
    type: Optional[str] = None
    platformsUsed: Optional[List[str]] = None
    bugBounty: Optional[str] = None

class KarmaObjectId(BaseModel):
    oid: Optional[str] = Field(None, alias="$oid")

class KarmaProgram(BaseModel):
    id: Optional[KarmaObjectId] = Field(None, alias="_id")
    programId: Optional[str] = None
    chainID: Optional[int] = None
    name: Optional[str] = None
    isValid: Optional[bool] = None
    isOnKarma: Optional[bool] = None
    communities: Optional[List[KarmaCommunity]] = None
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
    metadata: Optional[KarmaMetadata] = None

class KarmaRegistryResponse(BaseModel):
    programs: List[KarmaProgram]
    count: int
    totalPages: int
    currentPage: int
    hasNext: bool
    hasPrevious: bool

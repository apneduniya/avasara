from typing import Any, Optional

from pydantic import BaseModel


class FirstDollarCreator(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    profilePictureUrl: Optional[str] = None


class FirstDollarCompany(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    username: Optional[str] = None
    logoUrl: Optional[str] = None
    headerColor: Optional[str] = None


class FirstDollarCount(BaseModel):
    bountyApplications: Optional[int] = None
    bountyInterests: Optional[int] = None


class FirstDollarBounty(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    slug: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    contact: Optional[str] = None
    totalPrizePool: Optional[str] = None
    firstPlacePrize: Optional[str] = None
    secondPlacePrize: Optional[str] = None
    thirdPlacePrize: Optional[str] = None
    reward: Optional[str] = None
    paymentToken: Optional[str] = None
    submissionDeadline: Optional[str] = None
    winnerAnnouncementDate: Optional[str] = None
    publishedAt: Optional[str] = None
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
    visibility: Optional[str] = None
    geoLocking: Optional[str] = None
    participants: Optional[str] = None
    submissionType: Optional[str] = None
    acceptedSubmissionPlatforms: Optional[list[str]] = None
    company: Optional[FirstDollarCompany] = None
    creator: Optional[FirstDollarCreator] = None
    questions: Optional[list[str]] = None
    prizeDistribution: Optional[str] = None
    _count: Optional[FirstDollarCount] = None
    bountySkills: Optional[list[dict[str, Any]]] = None


class FirstDollarPagination(BaseModel):
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    hasMore: Optional[bool] = None


class FirstDollarBountiesResponse(BaseModel):
    success: bool
    data: list[FirstDollarBounty]
    pagination: Optional[FirstDollarPagination] = None

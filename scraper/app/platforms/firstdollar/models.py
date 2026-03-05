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


class FirstDollarJobSkill(BaseModel):
    id: Optional[str] = None
    jobId: Optional[str] = None
    skill: Optional[str] = None
    createdAt: Optional[str] = None


class FirstDollarJobCount(BaseModel):
    jobApplications: Optional[int] = None


class FirstDollarJob(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    status: Optional[str] = None
    slug: Optional[str] = None
    totalSalary: Optional[str] = None
    salaryCurrency: Optional[str] = None
    salaryMin: Optional[str] = None
    salaryMax: Optional[str] = None
    salaryNegotiable: Optional[str] = None
    salaryFrequency: Optional[str] = None
    jobLocation: Optional[str] = None
    jobType: Optional[str] = None
    deadline: Optional[str] = None
    questions: Optional[list[str]] = None
    contact: Optional[str] = None
    isFeatured: Optional[bool] = None
    viewCount: Optional[int] = None
    applicationCount: Optional[int] = None
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
    publishedAt: Optional[str] = None
    visibility: Optional[str] = None
    geoLocking: Optional[str] = None
    experienceLevel: Optional[str] = None
    applicationType: Optional[str] = None
    creator: Optional[FirstDollarCreator] = None
    company: Optional[FirstDollarCompany] = None
    jobSkills: Optional[list[FirstDollarJobSkill]] = None
    _count: Optional[FirstDollarJobCount] = None


class FirstDollarJobsResponse(BaseModel):
    success: bool
    data: list[FirstDollarJob]
    pagination: Optional[FirstDollarPagination] = None

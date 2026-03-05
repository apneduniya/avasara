from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SuperteamChapter(BaseModel):
    id: Optional[str] = None


class SuperteamSponsor(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    logo: Optional[str] = None
    isVerified: Optional[bool] = None
    st: Optional[bool] = None
    entityName: Optional[str] = None
    isCaution: Optional[bool] = None
    chapter: Optional[SuperteamChapter] = None


class SuperteamCount(BaseModel):
    Comments: Optional[int] = None
    Submission: Optional[int] = None


class SuperteamListing(BaseModel):
    id: Optional[str] = None
    rewardAmount: Optional[int] = None
    deadline: Optional[str] = None
    type: Optional[str] = None
    title: Optional[str] = None
    token: Optional[str] = None
    winnersAnnouncedAt: Optional[str] = None
    slug: Optional[str] = None
    isWinnersAnnounced: Optional[bool] = None
    isFeatured: Optional[bool] = None
    compensationType: Optional[str] = None
    minRewardAsk: Optional[int] = None
    maxRewardAsk: Optional[int] = None
    agentAccess: Optional[str] = None
    status: Optional[str] = None
    isPro: Optional[bool] = None
    count: Optional[SuperteamCount] = Field(None, alias="_count")
    sponsor: Optional[SuperteamSponsor] = None


class SuperteamPOC(BaseModel):
    id: Optional[str] = None
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    username: Optional[str] = None
    photo: Optional[str] = None


class SuperteamSkill(BaseModel):
    skills: Optional[str] = None
    subskills: Optional[List[str]] = None


class SuperteamListingDetails(SuperteamListing):
    description: Optional[str] = None
    commitmentDate: Optional[str] = None
    eligibility: Optional[List[Any]] = None
    rewards: Optional[Dict[str, float]] = None
    maxBonusSpots: Optional[int] = None
    usdValue: Optional[float] = None
    tokenUsdAtPublish: Optional[float] = None
    sponsorId: Optional[str] = None
    pocId: Optional[str] = None
    source: Optional[str] = None
    isPublished: Optional[bool] = None
    isActive: Optional[bool] = None
    isArchived: Optional[bool] = None
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
    applicationLink: Optional[str] = None
    skills: Optional[List[SuperteamSkill]] = None
    requirements: Optional[Any] = None
    templateId: Optional[str] = None
    region: Optional[str] = None
    pocSocials: Optional[str] = None
    hackathonprize: Optional[bool] = None
    applicationType: Optional[str] = None
    timeToComplete: Optional[str] = None
    references: Optional[Any] = None
    referredBy: Optional[str] = None
    publishedAt: Optional[str] = None
    isPrivate: Optional[bool] = None
    hackathonId: Optional[str] = None
    language: Optional[str] = None
    shouldSendEmail: Optional[bool] = None
    isFndnPaying: Optional[bool] = None
    discordMessageIds: Optional[Any] = None
    telegramMessageIds: Optional[Any] = None
    ai: Optional[Any] = None
    publishedBy: Optional[str] = None
    XWeeklyThread: Optional[str] = None
    XStandalonePost: Optional[str] = None
    poc: Optional[SuperteamPOC] = None
    Hackathon: Optional[Any] = None

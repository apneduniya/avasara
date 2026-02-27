from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field

class PeerlistLocation(BaseModel):
    city: Optional[str] = None
    country: Optional[str] = None
    countryCode: Optional[str] = None
    preference: Optional[str] = None

class PeerlistSkill(BaseModel):
    name: Optional[str] = None

class PeerlistRole(BaseModel):
    name: Optional[str] = None

class PeerlistEquity(BaseModel):
    option: Optional[bool] = None

class PeerlistCompanyPlans(BaseModel):
    name: Optional[str] = None
    addons: Optional[List[str]] = None
    expiryAt: Optional[str] = None

class PeerlistCompany(BaseModel):
    logo: Optional[str] = None
    name: Optional[str] = None
    domain: Optional[str] = None
    profileHandle: Optional[str] = None
    jobCount: Optional[int] = None
    plans: Optional[PeerlistCompanyPlans] = None
    payPerJob: Optional[bool] = None
    id: Optional[str] = None
    isClaimed: Optional[bool] = None
    tagline: Optional[str] = None

class PeerlistApplicationForm(BaseModel):
    candidateInfo: Optional[List[Any]] = None
    questions: Optional[List[Any]] = None
    socialLinks: Optional[List[Any]] = None

class PeerlistSalary(BaseModel):
    currency: Optional[str] = None
    min: Optional[float] = None
    max: Optional[float] = None
    unit: Optional[str] = None

class PeerlistJob(BaseModel):
    applyLink: Optional[str] = None
    jobTitle: Optional[str] = None
    jobType: Optional[str] = None
    jobDescription: Optional[str] = None
    jdImages: Optional[List[str]] = []
    department: Optional[str] = None
    locationPreference: Optional[str] = None
    location: Optional[List[PeerlistLocation]] = None
    companyId: Optional[str] = None
    companyDomain: Optional[str] = None
    publishedAt: Optional[str] = None
    airjob: Optional[bool] = None
    skills: Optional[List[PeerlistSkill]] = None
    secondarySkills: Optional[List[PeerlistSkill]] = None
    roles: Optional[List[PeerlistRole]] = None
    equity: Optional[PeerlistEquity] = None
    company: Optional[PeerlistCompany] = None
    applicationForm: Optional[PeerlistApplicationForm] = None
    version: Optional[int] = Field(None, alias="__v")
    jobId: Optional[str] = None
    salary: Optional[PeerlistSalary] = None
    internshipDuration: Optional[int] = None
    applyWPeerlist: Optional[bool] = None
    status: Optional[str] = None

class PeerlistJobsResponseData(BaseModel):
    jobs: List[PeerlistJob]

class PeerlistJobsResponse(BaseModel):
    success: bool
    data: PeerlistJobsResponseData

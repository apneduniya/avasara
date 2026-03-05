from enum import Enum


class FirstDollarAPIRoutes(Enum):
    """Enum for FirstDollar API routes."""

    BASE = "https://app.firstdollar.money/api"
    BOUNTIES = "/bounties"
    JOBS = "/jobs"

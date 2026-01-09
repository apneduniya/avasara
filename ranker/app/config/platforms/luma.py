import os
from typing import List

"""
Configuration helpers for Luma calendar ingestion.

These helpers keep the calendar IDs and API settings in one place so we can add
more sources or override values via environment variables without touching the
ingestion logic.
"""

DEFAULT_LUMA_CALENDAR_IDS: List[str] = [
    "cal-PEDkrB0q7KWkPyW", # Web3 Events
    "cal-E74MDlDKBaeAwXK", # The AI Collective
    "cal-61Cv6COs4g9GKw7", # Cursor Community
    "cal-8kMu3aybKx0bGhm", # Tech Events - Kolkata (maintained by Manish Bhaiya)
    "cal-yrYsEKDQ91hPMWy", # Build Club
]


def get_luma_calendar_ids() -> List[str]:
    """
    Return configured Luma calendar IDs.

    If the env var LUMA_CALENDAR_IDS is set, it should be a comma-separated
    string of calendar IDs. Otherwise we fall back to the default list.
    """
    raw_ids = os.getenv("LUMA_CALENDAR_IDS", "")
    if raw_ids:
        ids = [item.strip() for item in raw_ids.split(",") if item.strip()]
        if ids:
            return ids
    return DEFAULT_LUMA_CALENDAR_IDS


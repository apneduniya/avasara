from datetime import timedelta
from typing import Literal, Optional, Dict, Tuple, cast

from app.core.logging import logger
from shared.constants.timestamp import utc_now, UTCDateTime


# Type alias for deadline keywords
DeadlineKeyword = Literal['day', 'week', 'month', 'year']

# Simple, reusable mapping for deadline windows (in days)
DEADLINE_WINDOWS_DAYS: Dict[DeadlineKeyword, int] = {
    "day": 1,
    "week": 7,
    "month": 30,  # approximate, good enough for filtering UI
    "year": 365,
}


def get_deadline_range(keyword: Optional[DeadlineKeyword]) -> Optional[Tuple[UTCDateTime, UTCDateTime]]:
    """
    Resolve a human keyword like 'day', 'week', 'month', 'year' into a
    concrete [now, now+delta] datetime range in UTC.

    Returns None if the keyword is None/empty/invalid so callers can
    skip adding any deadline filter.
    """
    if not keyword:
        return None

    normalized = cast(DeadlineKeyword, keyword.lower().strip())
    days = DEADLINE_WINDOWS_DAYS.get(normalized)

    if days is None:
        logger.warning(f"deadline_filter: Unknown deadline keyword '{keyword}', ignoring filter")
        return None

    # Use timezone-aware UTC datetimes so it plays nicely with DB DateTime(timezone=True)
    now = utc_now()
    end = now + timedelta(days=days)

    return now, end


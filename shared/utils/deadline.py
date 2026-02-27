"""
Deadline filter helpers. Treat null deadline as "open" (not expired).
Null-deadline opportunities must be created within last 1 month.
"""

from datetime import timedelta

from sqlalchemy import or_, and_

from shared.constants.timestamp import utc_now

NULL_DEADLINE_MAX_AGE_DAYS = 30


def deadline_not_expired_condition(orm_class):
    """Include: (deadline >= now) OR (deadline IS NULL AND created_at within 1 month)."""
    now = utc_now()
    cutoff = now - timedelta(days=NULL_DEADLINE_MAX_AGE_DAYS)
    return or_(
        and_(orm_class.deadline.isnot(None), orm_class.deadline >= now),
        and_(orm_class.deadline.is_(None), orm_class.created_at >= cutoff),
    )


def deadline_expired_condition(orm_class):
    """SQLAlchemy condition: include only opportunities with past deadline."""
    now = utc_now()
    return and_(orm_class.deadline.isnot(None), orm_class.deadline < now)

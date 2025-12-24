import typing as t

from app.core.logging import logger
from app.config.settings import config


def interval_to_crontab(interval_seconds: int) -> str:
    """
    Convert interval in seconds to a crontab expression.
    This is used for Sentry monitor metadata.

    Args:
        interval_seconds: The interval in seconds

    Returns:
        A crontab expression

    Examples:
        10 seconds: */10 * * * *
        1 minute: */1 * * * *
        1 hour: 0 */1 * * *
        1 day: 0 0 */1 * *
    """
    if interval_seconds < 60:
        # Less than 1 minute: run every N seconds (approximate to minutes)
        minutes = max(1, interval_seconds // 60)
        return f"*/{minutes} * * * *"
    elif interval_seconds < 3600:
        # Less than 1 hour: run every N minutes
        minutes = interval_seconds // 60
        return f"*/{minutes} * * * *"
    elif interval_seconds < 86400:
        # Less than 1 day: run every N hours
        hours = interval_seconds // 3600
        return f"0 */{hours} * * *"
    else:
        # 1 day or more: run daily
        days = interval_seconds // 86400
        return f"0 0 */{days} * *"


def get_monitor_config(interval_seconds: int) -> dict:
    """
    Get Sentry monitor configuration based on interval

    Args:
        interval_seconds: The interval in seconds

    Returns:
        A Sentry monitor configuration

    Examples:
        {
            "schedule": {"type": "crontab", "value": "*/10 * * * *"},
            "timezone": "Europe/Vienna",
            "checkin_margin": 5,
            "max_runtime": 10,
            "failure_issue_threshold": 5,
            "recovery_threshold": 5,
        }
    """
    return {
        "schedule": {"type": "crontab", "value": interval_to_crontab(interval_seconds)},
        "timezone": "Europe/Vienna",
        "checkin_margin": 5,
        "max_runtime": 10,
        "failure_issue_threshold": 5,
        "recovery_threshold": 5,
    }


def get_monitor_slug(resource_hub_class: t.Type) -> str:
    """
    Generate monitor slug from resource hub class name

    Args:
        resource_hub_class: The resource hub class

    Returns:
        A monitor slug

    Examples:
        "resource-hub-superteam-bounty-listing"
        "resource-hub-luma-calendar"
        "resource-hub-karma-grants"
    """
    name = resource_hub_class.__name__.lower().replace("resourcehub", "")
    return f"resource-hub-{name}"


def start_sentry_checkin(monitor_slug: str, interval_seconds: int) -> str | None:
    """
    Start a Sentry cron check-in (only in production).
    
    Args:
        monitor_slug: The monitor slug identifier
        interval_seconds: The job interval in seconds
        
    Returns:
        Check-in ID if successful, None otherwise
    """
    if config.ENVIRONMENT != "production" or not config.SENTRY_ENABLED:
        return None
    
    try:
        from sentry_sdk.crons import capture_checkin
        from sentry_sdk.crons.consts import MonitorStatus
        
        monitor_config = get_monitor_config(interval_seconds)
        check_in_id = capture_checkin(
            monitor_slug=monitor_slug,
            status=MonitorStatus.IN_PROGRESS,
            monitor_config=monitor_config,
        )
        return check_in_id
    except Exception as e:
        logger.warning(f"Failed to start Sentry check-in: {e}")
        return None


def report_sentry_checkin(
    check_in_id: str | None,
    monitor_slug: str,
    status: str,
) -> None:
    """
    Report check-in status to Sentry (only in production).
    
    Args:
        check_in_id: The check-in ID from start_sentry_checkin
        monitor_slug: The monitor slug identifier
        status: Status string ("ok" or "error")
    """
    if not check_in_id or config.ENVIRONMENT != "production" or not config.SENTRY_ENABLED:
        return
    
    try:
        from sentry_sdk.crons import capture_checkin
        from sentry_sdk.crons.consts import MonitorStatus
        
        status_enum = MonitorStatus.OK if status == "ok" else MonitorStatus.ERROR
        capture_checkin(
            monitor_slug=monitor_slug,
            check_in_id=check_in_id,
            status=status_enum,
        )
    except Exception as e:
        logger.warning(f"Failed to report {status} to Sentry: {e}")


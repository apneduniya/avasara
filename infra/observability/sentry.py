"""Sentry observability utilities for cron monitoring."""

import re
from typing import Literal, TypedDict

from infra.log_config import logger
from infra.config import config


def interval_to_crontab(interval_seconds: int) -> str:
    """
    Convert interval in seconds to a crontab expression.
    This is used for Sentry monitor metadata.

    Args:
        interval_seconds: The interval in seconds (must be >= 60)

    Returns:
        A crontab expression string

    Examples:
        60 seconds (1 minute): */1 * * * *
        300 seconds (5 minutes): */5 * * * *
        3600 seconds (1 hour): 0 */1 * * *
        86400 seconds (1 day): 0 0 */1 * *
    """
    if interval_seconds < 60:
        # Minimum is 1 minute for crontab
        return "*/1 * * * *"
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


class MonitorSchedule(TypedDict):
    """Monitor schedule configuration"""
    type: Literal["crontab"]
    value: str


class MonitorConfig(TypedDict):
    """Sentry monitor configuration"""
    schedule: MonitorSchedule
    timezone: str
    checkin_margin: int
    max_runtime: int
    failure_issue_threshold: int
    recovery_threshold: int


def get_monitor_config(interval_seconds: int) -> MonitorConfig:
    """
    Get Sentry monitor configuration based on interval.

    Args:
        interval_seconds: The interval in seconds (must be >= 60)

    Returns:
        A Sentry monitor configuration dictionary
    """
    return MonitorConfig(
        schedule=MonitorSchedule(
            type="crontab",
            value=interval_to_crontab(interval_seconds)
        ),
        timezone="UTC",
        checkin_margin=5,
        max_runtime=10,
        failure_issue_threshold=5,
        recovery_threshold=5,
    )


def get_monitor_slug(resource_hub_class: type) -> str:
    """
    Generate monitor slug from resource hub class name.

    Args:
        resource_hub_class: The resource hub class

    Returns:
        A monitor slug string

    Examples:
        >>> class SuperteamBountyListingResourceHub:
        ...     pass
        >>> get_monitor_slug(SuperteamBountyListingResourceHub)
        'resource-hub-superteam-bounty-listing'
    """
    name = resource_hub_class.__name__.lower().replace("resourcehub", "")
    # Convert CamelCase to kebab-case
    name = re.sub(r'(?<!^)(?=[A-Z])', '-', name).lower()
    return f"resource-hub-{name}"


def start_sentry_checkin(monitor_slug: str, interval_seconds: int) -> str | None:
    """
    Start a Sentry cron check-in (only in production).
    
    Args:
        monitor_slug: The monitor slug identifier
        interval_seconds: The job interval in seconds (must be >= 60)
        
    Returns:
        Check-in ID if successful, None otherwise
        
    Raises:
        ValueError: If interval_seconds is less than 60
    """
    if config.ENVIRONMENT != "production" or not config.SENTRY_ENABLED:
        logger.debug(f"Skipping Sentry check-in for {monitor_slug} (not in production or Sentry disabled)")
        return None
    
    if interval_seconds < 60:
        raise ValueError("interval_seconds must be at least 60 (1 minute) for crontab expressions")
    
    try:
        from sentry_sdk.crons import capture_checkin
        from sentry_sdk.crons.consts import MonitorStatus
        
        monitor_config = get_monitor_config(interval_seconds)
        check_in_id = capture_checkin(
            monitor_slug=monitor_slug,
            status=MonitorStatus.IN_PROGRESS,
            monitor_config=monitor_config,  # pyright: ignore[reportArgumentType]
        )
        logger.debug(f"Started Sentry check-in for {monitor_slug}: {check_in_id}")
        return check_in_id
    except ImportError:
        logger.warning("sentry-sdk not installed, skipping check-in")
        return None
    except Exception as e:
        logger.warning(f"Failed to start Sentry check-in for {monitor_slug}: {e}", exc_info=True)
        return None


def report_sentry_checkin(
    check_in_id: str | None,
    monitor_slug: str,
    status: Literal["ok", "error"],
) -> None:
    """
    Report check-in status to Sentry (only in production).
    
    Args:
        check_in_id: The check-in ID from start_sentry_checkin
        monitor_slug: The monitor slug identifier
        status: Status string ("ok" or "error")
    """
    if not check_in_id:
        logger.debug(f"No check-in ID provided for {monitor_slug}, skipping Sentry report")
        return
    
    if config.ENVIRONMENT != "production" or not config.SENTRY_ENABLED:
        logger.debug(f"Skipping Sentry check-in report for {monitor_slug} (not in production or Sentry disabled)")
        return
    
    try:
        from sentry_sdk.crons import capture_checkin
        from sentry_sdk.crons.consts import MonitorStatus
        
        status_enum = MonitorStatus.OK if status == "ok" else MonitorStatus.ERROR
        _ = capture_checkin(
            monitor_slug=monitor_slug,
            check_in_id=check_in_id,
            status=status_enum,
        )
        logger.debug(f"Reported {status} status to Sentry for {monitor_slug}")
    except ImportError:
        logger.warning("sentry-sdk not installed, skipping check-in report")
    except Exception as e:
        logger.warning(f"Failed to report {status} status to Sentry for {monitor_slug}: {e}", exc_info=True)


"""
Trending scheduler for the ranker service.
"""

import logging
from datetime import timedelta

from infra.scheduler.base import BaseScheduler
from app.scheduler.jobs import (
    update_recent_trending_scores,
    full_trending_recalculation,
    cleanup_orphaned_rankings
)
from infra.config import config
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


class TrendingScheduler(BaseScheduler):
    """Scheduler for trending score calculation jobs."""
    
    def __init__(self):
        super().__init__()
        logger.info("⏰ Trending Scheduler Initialized")

    def create_schedules(self) -> None:
        """Create schedules for trending score calculations."""
        
        # Recent updates job (every 5 minutes)
        recent_interval_minutes = getattr(config, 'TRENDING_RECENT_UPDATE_MINUTES', 5)
        
        if config.APSCHEDULER_RUN_ON_STARTUP:
            recent_next_run = utc_now() + timedelta(minutes=1)  # Start after 1 minute
            run_mode = "immediate"
        else:
            recent_next_run = utc_now() + timedelta(minutes=recent_interval_minutes)
            run_mode = "delayed"
        
        logger.info(
            f"⏰ Scheduling Recent Updates | "
            f"Interval: {recent_interval_minutes}m | "
            f"Mode: {run_mode} | Next: {recent_next_run.strftime('%H:%M:%S')}"
        )
        
        self.add_job(
            func=update_recent_trending_scores,
            trigger='interval',
            seconds=recent_interval_minutes * 60,
            next_run_time=recent_next_run,
            job_id='trending_recent_update'
        )
        
        # Full recalculation job (every 2 hours)
        full_interval_hours = getattr(config, 'TRENDING_FULL_UPDATE_HOURS', 2)
        
        if config.APSCHEDULER_RUN_ON_STARTUP:
            full_next_run = utc_now() + timedelta(minutes=5)  # Start after 5 minutes
        else:
            full_next_run = utc_now() + timedelta(hours=full_interval_hours)
        
        logger.info(
            f"⏰ Scheduling Full Recalculation | "
            f"Interval: {full_interval_hours}h | "
            f"Mode: {run_mode} | Next: {full_next_run.strftime('%H:%M:%S')}"
        )
        
        self.add_job(
            func=full_trending_recalculation,
            trigger='interval',
            seconds=full_interval_hours * 3600,
            next_run_time=full_next_run,
            job_id='trending_full_update'
        )
        
        # Ranking cleanup job (every 6 hours)
        cleanup_interval_hours = getattr(config, 'RANKING_CLEANUP_INTERVAL_HOURS', 6)
        
        if config.APSCHEDULER_RUN_ON_STARTUP:
            cleanup_next_run = utc_now() + timedelta(minutes=10)  # Start after 10 minutes
        else:
            cleanup_next_run = utc_now() + timedelta(hours=cleanup_interval_hours)
        
        logger.info(
            f"⏰ Scheduling Ranking Cleanup | "
            f"Interval: {cleanup_interval_hours}h | "
            f"Next: {cleanup_next_run.strftime('%H:%M:%S')}"
        )
        
        self.add_job(
            func=cleanup_orphaned_rankings,
            trigger='interval',
            seconds=cleanup_interval_hours * 3600,
            next_run_time=cleanup_next_run,
            job_id='ranking_cleanup'
        )

"""
Resource hub scheduler for the scraper service.
"""

import logging
from datetime import timedelta

from infra.scheduler.base import BaseScheduler
from app.scheduler.jobs import create_resource_hub_background_job
from infra.config import config
from app.core.resource_hub import ResourceHub
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


class ResourceHubScheduler(BaseScheduler):
    """Scheduler for resource hub scraping jobs."""
    
    def __init__(self):
        super().__init__()
        self.resource_hubs: dict[str, ResourceHub] = {}
        logger.info("⏰ ResourceHub Scheduler Initialized")

    def register_resource_hub(self, platform_name: str, resource_hub: ResourceHub) -> None:
        """Register a resource hub for scheduling.
        
        Args:
            platform_name: Platform name
            resource_hub: Resource hub instance to register
        """
        self.resource_hubs[platform_name] = resource_hub
        logger.info(
            f"✅ Resource Hub Registered | Platform: {platform_name} | "
            f"Total: {len(self.resource_hubs)}"
        )

    def create_schedules(self) -> None:
        """Create schedules for all registered resource hubs."""
        for platform_name, resource_hub in self.resource_hubs.items():

            job_id = f"resource_hub_{platform_name}"
            
            # Calculate next run time
            if config.APSCHEDULER_RUN_ON_STARTUP:
                next_run_time = utc_now()
                run_mode = "immediate"
            else:
                next_run_time = utc_now() + timedelta(seconds=resource_hub.interval_time)
                run_mode = "delayed"
            
            interval_hours = resource_hub.interval_time / 3600
            logger.info(
                f"⏰ Scheduling Job | Platform: {platform_name} | "
                f"Interval: {resource_hub.interval_time}s ({interval_hours:.1f}h) | "
                f"Mode: {run_mode} | Next: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            self.add_job(
                func=create_resource_hub_background_job,
                args=[platform_name, resource_hub],
                trigger='interval',
                seconds=resource_hub.interval_time,
                next_run_time=next_run_time,
                job_id=job_id
            )

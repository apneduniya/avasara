"""
Resource hub scheduler for the scraper service.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Type

from app.scheduler.base import BaseScheduler
from app.scheduler.jobs import create_resource_hub_background_job
from infra.config import config

logger = logging.getLogger(__name__)


class ResourceHubScheduler(BaseScheduler):
    """Scheduler for resource hub scraping jobs."""
    
    def __init__(self):
        super().__init__()
        self.resource_hubs: List[Type] = []
        logger.info("⏰ ResourceHub Scheduler Initialized")

    def register_resource_hub(self, resource_hub: Type) -> None:
        """Register a resource hub for scheduling.
        
        Args:
            resource_hub: Resource hub class to register
        """
        self.resource_hubs.append(resource_hub)
        logger.info(
            f"✅ Resource Hub Registered | Hub: {resource_hub.__name__} | "
            f"Total: {len(self.resource_hubs)}"
        )

    def create_schedules(self) -> None:
        """Create schedules for all registered resource hubs."""
        for resource_hub_class in self.resource_hubs:
            # Create an instance to access the interval property
            resource_hub = resource_hub_class()
            interval = resource_hub.interval_time
            
            job_id = f"resource_hub_{resource_hub_class.__name__}"
            
            # Calculate next run time
            if config.APSCHEDULER_RUN_ON_STARTUP:
                next_run_time = datetime.now()
                run_mode = "immediate"
            else:
                next_run_time = datetime.now() + timedelta(seconds=interval)
                run_mode = "delayed"
            
            interval_hours = interval / 3600
            logger.info(
                f"⏰ Scheduling Job | Hub: {resource_hub_class.__name__} | "
                f"Interval: {interval}s ({interval_hours:.1f}h) | "
                f"Mode: {run_mode} | Next: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            self.add_job(
                func=create_resource_hub_background_job,
                args=[resource_hub_class],
                trigger='interval',
                seconds=interval,
                next_run_time=next_run_time,
                job_id=job_id
            )

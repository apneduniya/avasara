import typing as t
from datetime import datetime

from app.core.logging import logger
from app.config.settings import config
from app.service.core.scheduler import BaseScheduler
from app.service.core.resource_hub import ResourceHub
from app.service.scheduler.jobs.resource_hub import create_resource_hub_background_job


class ResourceHubScheduler(BaseScheduler):
    """
    Scheduler specifically for resource hubs
    """
    
    def __init__(self):
        super().__init__()
        self.resource_hubs: t.List[t.Type[ResourceHub]] = []
        logger.info("⏰ ResourceHub Scheduler Initialized | Status: Ready to register resource hubs")

    def register_resource_hub(self, resource_hub: t.Type[ResourceHub]) -> None:
        """
        Register a resource hub for scheduling
        
        Args:
            resource_hub (Type[ResourceHub]): Resource hub class to register
        """
        self.resource_hubs.append(resource_hub)
        logger.info(
            f"✅ Resource Hub Registered | Hub: {resource_hub.__name__} | "
            f"Total registered: {len(self.resource_hubs)}"
        )

    def create_schedules(self) -> None:
        """Create schedules for all registered resource hubs"""
        for resource_hub_class in self.resource_hubs:
            # Create an instance to access the property
            resource_hub = resource_hub_class()
            interval = resource_hub.interval_time
            
            job_id = f"resource_hub_{resource_hub_class.__name__}"
            
            # Calculate next run time - if not running on startup, schedule for the interval time from now
            next_run_time = None
            run_mode = "immediate"
            if config.APSCHEDULER_RUN_ON_STARTUP:
                next_run_time = datetime.now()
            else:
                # Schedule for the interval time from now
                from datetime import timedelta
                next_run_time = datetime.now() + timedelta(seconds=interval)
                run_mode = "delayed"
            
            interval_hours = interval / 3600
            logger.info(
                f"⏰ Scheduling Job | Hub: {resource_hub_class.__name__} | "
                f"Interval: {interval}s ({interval_hours:.1f}h) | "
                f"Mode: {run_mode} | Next run: {next_run_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            self.add_job(
                func=create_resource_hub_background_job,
                args=[resource_hub_class],
                trigger='interval',
                seconds=interval,
                next_run_time=next_run_time,
                job_id=job_id
            ) 
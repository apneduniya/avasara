"""
Base scheduler infrastructure for all services.
"""

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Callable, List, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler  # pyright: ignore[reportMissingTypeStubs]
from apscheduler.jobstores.memory import MemoryJobStore  # pyright: ignore[reportMissingTypeStubs]
from apscheduler.executors.asyncio import AsyncIOExecutor  # pyright: ignore[reportMissingTypeStubs]
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR  # pyright: ignore[reportMissingTypeStubs]

logger = logging.getLogger(__name__)


class BaseScheduler(ABC):
    """Abstract base class for all schedulers."""
    
    def __init__(self):
        # Configure job stores and executors
        jobstores = {
            'default': MemoryJobStore()
        }
        
        executors = {
            'default': AsyncIOExecutor()
        }
        
        job_defaults = {
            'coalesce': False,
            'max_instances': 1,
            'misfire_grace_time': 30
        }
        
        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults
        )
        
        # Add event listeners
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        
        logger.info(f"Initialized {self.__class__.__name__}")

    @abstractmethod
    def create_schedules(self) -> None:
        """Create all necessary schedules."""
        pass

    def start(self) -> None:
        """Start the scheduler."""
        logger.info(f"Starting {self.__class__.__name__}")
        self.scheduler.start()
        
        # Log scheduler status
        jobs = self.scheduler.get_jobs()
        logger.info(f"Scheduler started with {len(jobs)} jobs")
        for job in jobs:
            logger.info(f"  - Job {job.id}: next run at {job.next_run_time}")

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the scheduler.
        
        Args:
            wait: If True, wait for running jobs to complete. If False, shutdown immediately.
        """
        logger.info(f"Shutting down {self.__class__.__name__}")
        if wait:
            self.scheduler.shutdown(wait=True)
        else:
            self.scheduler.shutdown(wait=False)

    def _job_executed(self, event: Any) -> None:
        """Event listener for successful job execution."""
        logger.info(f"Job {event.job_id} executed successfully")

    def _job_error(self, event: Any) -> None:
        """Event listener for job execution errors."""
        logger.error(f"Job {event.job_id} failed with exception: {event.exception}")

    def add_job(
        self, 
        func: Callable, 
        args: List[Any] | None = None, 
        trigger: str = 'interval', 
        seconds: int | None = None, 
        next_run_time: datetime | None = None, 
        job_id: str | None = None
    ) -> None:
        """Add a job to the scheduler.
        
        Args:
            func: Function to schedule
            args: Arguments for the function
            trigger: Trigger type (default: 'interval')
            seconds: Interval in seconds
            next_run_time: When to run next
            job_id: Unique identifier for the job
        """
        job_id = job_id or f"{func.__name__}_{id(func)}"
        
        self.scheduler.add_job(
            func=func,
            args=args,
            trigger=trigger,
            seconds=seconds,
            next_run_time=next_run_time,
            id=job_id,
            replace_existing=True
        )
        
        job = self.scheduler.get_job(job_id)
        if job:
            logger.info(f"Added job {job_id}, next run: {job.next_run_time}")

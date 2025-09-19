import typing as t
from abc import ABC, abstractmethod
from datetime import datetime

from app.core.logging import logger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from app.config.settings import config


class BaseScheduler(ABC):
    """
    Abstract base class for all schedulers
    """
    
    def __init__(self):
        # Configure job stores and executors
        # Use SQLAlchemy job store for persistence in production
        if config.ENVIRONMENT == "production" and config.DATABASE_URL:
            jobstores = {
                'default': SQLAlchemyJobStore(url=config.DATABASE_URL)
            }
            logger.info("Using SQLAlchemy job store for persistence")
        else:
            jobstores = {
                'default': MemoryJobStore()
            }
            logger.info("Using in-memory job store")
        
        executors = {
            'default': AsyncIOExecutor()
        }
        job_defaults = {
            'coalesce': False,
            'max_instances': 1,
            'misfire_grace_time': 30  # Allow jobs to run up to 30 seconds late
        }
        
        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults
        )
        
        # Add event listeners for debugging
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        
        logger.info(f"Initialized {self.__class__.__name__}")

    @abstractmethod
    def create_schedules(self) -> None:
        """Create all necessary schedules"""
        pass

    def start(self) -> None:
        """Start the scheduler"""
        logger.info(f"Starting {self.__class__.__name__}")
        self.scheduler.start()
        
        # Log scheduler status
        jobs = self.scheduler.get_jobs()
        logger.info(f"Scheduler started with {len(jobs)} jobs")
        for job in jobs:
            logger.info(f"  - Job {job.id}: {job.name} (next run: {job.next_run_time})")

    def shutdown(self) -> None:
        """Shutdown the scheduler"""
        logger.info(f"Shutting down {self.__class__.__name__}")
        self.scheduler.shutdown()

    def _job_executed(self, event):
        """Event listener for successful job execution"""
        logger.info(f"Job {event.job_id} executed successfully at {event.scheduled_run_time}")

    def _job_error(self, event):
        """Event listener for job execution errors"""
        logger.error(f"Job {event.job_id} failed with exception: {event.exception}")

    def add_job(self, func: t.Callable, args: t.List = None, trigger: str = 'interval', 
                seconds: int = None, next_run_time: datetime = None, job_id: str = None) -> None:
        """
        Add a job to the scheduler
        
        Args:
            func (Callable): Function to schedule
            args (List, optional): Arguments for the function. Defaults to None.
            trigger (str, optional): Trigger type. Defaults to 'interval'.
            seconds (int, optional): Interval in seconds. Defaults to None.
            next_run_time (datetime, optional): When to run next. Defaults to None.
            job_id (str, optional): Unique identifier for the job. Defaults to None.
        """
        job_id = job_id or f"{func.__name__}_{id(func)}"
        logger.info(f"Adding job {job_id} for {func.__name__} with trigger {trigger}")
        
        self.scheduler.add_job(
            func=func,
            args=args,
            trigger=trigger,
            seconds=seconds,
            next_run_time=next_run_time,
            id=job_id,
            replace_existing=True  # Replace existing job with same ID
        )
        
        # Log next run time
        job = self.scheduler.get_job(job_id)
        if job:
            logger.info(f"Job {job_id} next run time: {job.next_run_time}")

    def get_status(self) -> dict:
        """Get scheduler status for debugging"""
        jobs = self.scheduler.get_jobs()
        return {
            "running": self.scheduler.running,
            "job_count": len(jobs),
            "jobs": [
                {
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                }
                for job in jobs
            ]
        } 
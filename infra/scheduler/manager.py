"""
Scheduler manager for managing multiple schedulers across services.
"""

import logging
from typing import List

from infra.scheduler.base import BaseScheduler

logger = logging.getLogger(__name__)


class SchedulerManager:
    """Manager for all schedulers in a service."""
    
    def __init__(self):
        self.schedulers: List[BaseScheduler] = []
        logger.info("Initialized SchedulerManager")

    def register_scheduler(self, scheduler: BaseScheduler) -> None:
        """Register a scheduler with the manager.
        
        Args:
            scheduler: Scheduler to register
        """
        self.schedulers.append(scheduler)
        logger.info(f"Registered scheduler: {scheduler.__class__.__name__}")

    def create_all_schedules(self) -> None:
        """Create schedules for all registered schedulers."""
        for scheduler in self.schedulers:
            try:
                logger.info(f"Creating schedules for {scheduler.__class__.__name__}")
                scheduler.create_schedules()
            except Exception as e:
                logger.error(f"Error creating schedules for {scheduler.__class__.__name__}: {e}")

    def start_all(self) -> None:
        """Start all registered schedulers."""
        for scheduler in self.schedulers:
            try:
                logger.info(f"Starting {scheduler.__class__.__name__}")
                scheduler.start()
            except Exception as e:
                logger.error(f"Error starting {scheduler.__class__.__name__}: {e}")

    def shutdown_all(self, wait: bool = True) -> None:
        """Shutdown all registered schedulers.
        
        Args:
            wait: If True, wait for running jobs to complete. If False, shutdown immediately.
        """
        for scheduler in self.schedulers:
            try:
                logger.info(f"Shutting down {scheduler.__class__.__name__}")
                scheduler.shutdown(wait=wait)
            except Exception as e:
                logger.error(f"Error shutting down {scheduler.__class__.__name__}: {e}")

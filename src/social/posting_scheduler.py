"""
Posting Scheduler for MetaAdsAI
Handles automated scheduling of social media posts.
"""

import time
from datetime import datetime, timedelta
from threading import Thread
from typing import Callable, List, Optional

import schedule

from src.config import get_config
from src.utils.logging_system import get_scheduler_logger

logger = get_scheduler_logger()


class PostingScheduler:
    """Automated posting scheduler for social media content."""

    def __init__(self):
        self.config = get_config()
        self.posting_times = self.config.schedule.posting_times
        self.timezone = self.config.schedule.timezone
        self.running = False
        self._thread: Optional[Thread] = None
        self._jobs = []

    def add_job(
        self,
        func: Callable,
        time_str: str,
        job_name: Optional[str] = None
    ):
        """Add a posting job at specified time."""
        job = schedule.every().day.at(time_str).do(func)
        job.tag(job_name or f"job_{len(self._jobs)}")
        self._jobs.append(job)
        logger.info(f"Scheduled job at {time_str}: {job_name or func.__name__}")

    def add_interval_job(
        self,
        func: Callable,
        interval: int,
        unit: str = "hours",
        job_name: Optional[str] = None
    ):
        """Add an interval-based job."""
        if unit == "hours":
            job = schedule.every(interval).hours.do(func)
        elif unit == "minutes":
            job = schedule.every(interval).minutes.do(func)
        else:
            job = schedule.every(interval).days.do(func)

        job.tag(job_name or f"interval_job_{len(self._jobs)}")
        self._jobs.append(job)
        logger.info(f"Scheduled interval job every {interval} {unit}: {job_name or func.__name__}")

    def remove_job(self, job_name: str):
        """Remove a job by name."""
        for job in schedule.get_jobs():
            if job_name in job.tags:
                schedule.cancel_job(job)
                logger.info(f"Removed job: {job_name}")
                break

    def clear_all_jobs(self):
        """Clear all scheduled jobs."""
        schedule.clear()
        self._jobs.clear()
        logger.info("Cleared all scheduled jobs")

    def setup_default_schedule(self, posting_func: Callable):
        """Setup default posting schedule (09:00, 15:00, 21:00)."""
        for time_str in self.posting_times:
            self.add_job(posting_func, time_str, f"daily_post_{time_str}")
        logger.info(f"Setup default posting schedule: {self.posting_times}")

    def _run_continuously(self, interval: int = 1):
        """Run scheduler in background thread."""
        self.running = True
        logger.info("Scheduler started")

        while self.running:
            schedule.run_pending()
            time.sleep(interval)

        logger.info("Scheduler stopped")

    def start(self, blocking: bool = True):
        """Start the scheduler."""
        if blocking:
            self._run_continuously()
        else:
            self._thread = Thread(target=self._run_continuously, daemon=True)
            self._thread.start()
            logger.info("Scheduler started in background")

    def stop(self):
        """Stop the scheduler."""
        self.running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Scheduler stopped")

    def get_next_run(self) -> Optional[datetime]:
        """Get next scheduled run time."""
        jobs = schedule.get_jobs()
        if jobs:
            next_job = min(jobs, key=lambda j: j.next_run)
            return next_job.next_run
        return None

    def get_all_jobs(self) -> List[dict]:
        """Get all scheduled jobs."""
        return [
            {
                "name": list(job.tags)[0] if job.tags else "unnamed",
                "next_run": job.next_run,
                "interval": str(job.interval),
                "unit": job.unit
            }
            for job in schedule.get_jobs()
        ]


class MultiPlatformScheduler:
    """Scheduler that handles multiple platform schedules."""

    def __init__(self):
        self.schedulers: dict[str, PostingScheduler] = {}

    def create_platform_scheduler(
        self,
        platform: str,
        times: Optional[List[str]] = None
    ) -> PostingScheduler:
        """Create a scheduler for a specific platform."""
        scheduler = PostingScheduler()
        if times:
            scheduler.posting_times = times
        self.schedulers[platform] = scheduler
        return scheduler

    def start_all(self):
        """Start all platform schedulers."""
        for platform, scheduler in self.schedulers.items():
            scheduler.start(blocking=False)
            logger.info(f"Started scheduler for {platform}")

    def stop_all(self):
        """Stop all platform schedulers."""
        for platform, scheduler in self.schedulers.items():
            scheduler.stop()
            logger.info(f"Stopped scheduler for {platform}")


# Global scheduler instance
_scheduler_instance: Optional[PostingScheduler] = None


def get_scheduler() -> PostingScheduler:
    """Get or create global scheduler singleton."""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = PostingScheduler()
    return _scheduler_instance

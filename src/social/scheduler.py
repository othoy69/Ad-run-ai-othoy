"""
Social Media Scheduler for MetaAdsAI
Handles scheduled posting at specific times.
"""

import time
from datetime import datetime
from threading import Thread
from typing import Callable, List, Optional

from src.config import get_config
from src.utils.logging_system import get_scheduler_logger

logger = get_scheduler_logger()


class SocialScheduler:
    """Scheduler for social media posts at specific times."""

    DEFAULT_TIMES = ["09:00", "15:00", "21:00"]

    def __init__(self):
        self.config = get_config()
        self.posting_times = self.config.schedule.posting_times or self.DEFAULT_TIMES
        self.timezone = self.config.schedule.timezone
        self.running = False
        self._thread: Optional[Thread] = None
        self._last_post_date: Optional[str] = None

    def set_posting_times(self, times: List[str]):
        """Set posting times (24-hour format)."""
        self.posting_times = times
        logger.info(f"Updated posting times: {times}")

    def get_next_post_time(self) -> Optional[datetime]:
        """Calculate next posting time."""
        now = datetime.now()
        current_time = now.time()

        for time_str in sorted(self.posting_times):
            hour, minute = map(int, time_str.split(':'))
            from datetime import time as dtime
            target_time = dtime(hour, minute)

            if current_time < target_time:
                # Next post today
                next_time = now.replace(
                    hour=hour,
                    minute=minute,
                    second=0,
                    microsecond=0
                )
                return next_time

        # No more posts today, return first time tomorrow
        first_time = self.posting_times[0]
        hour, minute = map(int, first_time.split(':'))
        next_time = now.replace(
            hour=hour,
            minute=minute,
            second=0,
            microsecond=0
        )
        from datetime import timedelta
        return next_time + timedelta(days=1)

    def should_post_now(self) -> bool:
        """Check if we should post now based on schedule."""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        today_str = now.strftime("%Y-%m-%d")

        # Only post once per time slot per day
        if self._last_post_date == f"{today_str}_{current_time}":
            return False

        return current_time in self.posting_times

    def mark_posted(self):
        """Mark current time as posted."""
        now = datetime.now()
        self._last_post_date = f"{now.strftime('%Y-%m-%d')}_{now.strftime('%H:%M')}"

    def run_loop(
        self,
        post_func: Callable[[], None],
        check_interval: int = 60
    ):
        """Run the scheduler loop."""
        self.running = True
        logger.info("Social scheduler started")

        while self.running:
            if self.should_post_now():
                try:
                    logger.info(f"Running scheduled post at {datetime.now()}")
                    post_func()
                    self.mark_posted()
                except Exception as e:
                    logger.error(f"Scheduled post failed: {e}")

            time.sleep(check_interval)

    def start(
        self,
        post_func: Callable[[], None],
        blocking: bool = True,
        check_interval: int = 60
    ):
        """Start the scheduler."""
        if blocking:
            self.run_loop(post_func, check_interval)
        else:
            self._thread = Thread(
                target=self.run_loop,
                args=(post_func, check_interval),
                daemon=True
            )
            self._thread.start()
            logger.info("Social scheduler started in background")

    def stop(self):
        """Stop the scheduler."""
        self.running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Social scheduler stopped")

    def get_status(self) -> dict:
        """Get scheduler status."""
        next_time = self.get_next_post_time()
        return {
            "running": self.running,
            "posting_times": self.posting_times,
            "timezone": self.timezone,
            "next_post": next_time.isoformat() if next_time else None,
            "last_post_date": self._last_post_date
        }


# Singleton
_scheduler_instance: Optional[SocialScheduler] = None


def get_social_scheduler() -> SocialScheduler:
    """Get social scheduler singleton."""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = SocialScheduler()
    return _scheduler_instance

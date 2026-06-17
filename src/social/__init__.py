"""
Social Module for MetaAdsAI - Updated with Phase 2 components.
"""

from src.social.automation import SocialAutomationEngine, get_social_engine
from src.social.poster import SocialMediaPoster, AutoPoster, get_poster, get_auto_poster
from src.social.scheduler import SocialScheduler, get_social_scheduler
from src.social.posting_scheduler import PostingScheduler, get_scheduler

__all__ = [
    # Core automation
    'SocialAutomationEngine',
    'get_social_engine',
    # Posting
    'SocialMediaPoster',
    'AutoPoster',
    'get_poster',
    'get_auto_poster',
    # Scheduling
    'SocialScheduler',
    'get_social_scheduler',
    'PostingScheduler',
    'get_scheduler',
]

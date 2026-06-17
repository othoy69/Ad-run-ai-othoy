"""
Social Media Automation Engine for MetaAdsAI
Handles auto-posting to Facebook, Instagram, and TikTok.
"""

import os
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.api import get_meta_api, get_tiktok_api
from src.config import get_config
from src.creative_lab.caption_generator import CaptionGenerator
from src.utils.logging_system import get_social_logger

logger = get_social_logger()


@dataclass
class Content:
    """Social media content."""
    file_path: str
    content_type: str  # 'image' or 'video'
    platform: str  # 'facebook', 'instagram', 'tiktok'
    caption: str = ""
    scheduled_time: Optional[datetime] = None


@dataclass
class PostResult:
    """Result of a post operation."""
    platform: str
    post_id: str
    success: bool
    message: str
    permalink: Optional[str] = None


class SocialAutomationEngine:
    """Main social media automation engine."""

    PLATFORMS = ['facebook', 'instagram', 'tiktok']

    def __init__(self):
        self.config = get_config()
        self.meta_api = get_meta_api()
        self.tiktok_api = get_tiktok_api()
        self.caption_generator = CaptionGenerator()
        self._setup_content_directories()

    def _setup_content_directories(self):
        """Setup and validate content directories."""
        self.images_path = Path(self.config.content.images_path)
        self.videos_path = Path(self.config.content.videos_path)

        # Create directories if they don't exist
        self.images_path.mkdir(parents=True, exist_ok=True)
        self.videos_path.mkdir(parents=True, exist_ok=True)

        logger.info(f"Content directories: images={self.images_path}, videos={self.videos_path}")

    def get_available_content(
        self,
        content_type: Optional[str] = None,
        platform: Optional[str] = None
    ) -> List[Content]:
        """Get available content files from assets directory."""
        content_items = []

        # Get images
        if content_type is None or content_type == 'image':
            for img_path in self.images_path.glob('*'):
                if img_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                    content_items.append(Content(
                        file_path=str(img_path),
                        content_type='image',
                        platform=platform or 'all',
                        caption=""
                    ))

        # Get videos
        if content_type is None or content_type == 'video':
            for vid_path in self.videos_path.glob('*'):
                if vid_path.suffix.lower() in ['.mp4', '.mov', '.avi', '.webm']:
                    content_items.append(Content(
                        file_path=str(vid_path),
                        content_type='video',
                        platform=platform or 'all',
                        caption=""
                    ))

        logger.info(f"Found {len(content_items)} content files")
        return content_items

    def generate_caption(
        self,
        content: Content,
        platform: str
    ) -> str:
        """Generate caption for content."""
        return self.caption_generator.generate(
            content_type=content.content_type,
            platform=platform
        )

    def post_to_facebook(
        self,
        content: Content,
        caption: Optional[str] = None
    ) -> PostResult:
        """Post content to Facebook."""
        if not self.meta_api:
            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message='Meta API not configured'
            )

        try:
            if content.content_type == 'image':
                post = self.meta_api.create_page_post(
                    message=caption or content.caption,
                    image_path=content.file_path
                )
            else:
                post = self.meta_api.create_page_post(
                    message=caption or content.caption,
                    link=None  # Video upload handled differently
                )

            if post:
                logger.info(f"Posted to Facebook: {post.post_id}")
                return PostResult(
                    platform='facebook',
                    post_id=post.post_id,
                    success=True,
                    message='Posted successfully',
                    permalink=post.permalink_url
                )

            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message='Failed to post'
            )

        except Exception as e:
            logger.error(f"Facebook post failed: {e}")
            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message=str(e)
            )

    def post_to_instagram(
        self,
        content: Content,
        caption: Optional[str] = None
    ) -> PostResult:
        """Post content to Instagram."""
        if not self.meta_api:
            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message='Meta API not configured'
            )

        try:
            # Instagram requires image URL (not local path)
            # In production, you'd upload to a CDN first
            caption = caption or content.caption

            if content.content_type == 'image':
                # For demo, use a placeholder URL
                # In production, upload to CDN and get URL
                image_url = f"https://example.com/uploads/{Path(content.file_path).name}"

                media_id = self.meta_api.create_instagram_media(
                    image_url=image_url,
                    caption=caption
                )

                if media_id:
                    if self.meta_api.publish_instagram_media(media_id):
                        return PostResult(
                            platform='instagram',
                            post_id=media_id,
                            success=True,
                            message='Posted successfully'
                        )

            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message='Failed to post to Instagram'
            )

        except Exception as e:
            logger.error(f"Instagram post failed: {e}")
            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message=str(e)
            )

    def post_to_tiktok(
        self,
        content: Content,
        caption: Optional[str] = None
    ) -> PostResult:
        """Post content to TikTok."""
        if not self.tiktok_api:
            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message='TikTok API not configured'
            )

        try:
            if content.content_type == 'video':
                # Upload video to TikTok
                title = caption or content.caption[:100]  # TikTok title limit

                video_id = self.tiktok_api.upload_video(
                    file_path=content.file_path,
                    title=title
                )

                if video_id:
                    logger.info(f"Posted to TikTok: {video_id}")
                    return PostResult(
                        platform='tiktok',
                        post_id=video_id,
                        success=True,
                        message='Posted successfully'
                    )

            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message='TikTok requires video content'
            )

        except Exception as e:
            logger.error(f"TikTok post failed: {e}")
            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message=str(e)
            )

    def post_to_all_platforms(
        self,
        content: Content,
        platforms: Optional[List[str]] = None,
        custom_captions: Optional[dict] = None
    ) -> List[PostResult]:
        """Post content to multiple platforms."""
        if platforms is None:
            platforms = self.PLATFORMS

        results = []
        captions = custom_captions or {}

        for platform in platforms:
            # Generate caption for this platform
            caption = captions.get(platform) or self.generate_caption(content, platform)

            if platform == 'facebook':
                results.append(self.post_to_facebook(content, caption))
            elif platform == 'instagram':
                results.append(self.post_to_instagram(content, caption))
            elif platform == 'tiktok':
                results.append(self.post_to_tiktok(content, caption))

        return results

    def schedule_post(
        self,
        content: Content,
        platforms: List[str],
        scheduled_time: datetime
    ) -> dict:
        """Schedule a post for later."""
        # This would integrate with a scheduler
        logger.info(f"Scheduled post for {scheduled_time}: {content.file_path}")

        return {
            "content": content.file_path,
            "platforms": platforms,
            "scheduled_time": scheduled_time.isoformat(),
            "status": "scheduled"
        }

    def get_content_for_posting(self) -> Optional[Content]:
        """Get random content for posting."""
        all_content = self.get_available_content()

        if not all_content:
            logger.warning("No content available for posting")
            return None

        return random.choice(all_content)


class ContentQueue:
    """Queue for managing content to be posted."""

    def __init__(self):
        self.queue: List[Content] = []

    def add(self, content: Content):
        """Add content to queue."""
        self.queue.append(content)
        logger.info(f"Added to queue: {content.file_path}")

    def get_next(self) -> Optional[Content]:
        """Get next content from queue."""
        if self.queue:
            return self.queue.pop(0)
        return None

    def size(self) -> int:
        """Get queue size."""
        return len(self.queue)


# Singleton instance
_social_engine_instance: Optional[SocialAutomationEngine] = None


def get_social_engine() -> SocialAutomationEngine:
    """Get or create social engine singleton."""
    global _social_engine_instance
    if _social_engine_instance is None:
        _social_engine_instance = SocialAutomationEngine()
    return _social_engine_instance

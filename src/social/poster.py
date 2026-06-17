"""
Social Media Poster for MetaAdsAI
Handles posting content to Facebook, Instagram, and TikTok.
"""

import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.api import get_meta_api, get_tiktok_api
from src.config import get_config
from src.creative_lab.caption_generator import CaptionGenerator

# Lazy logger initialization
_logger = None


def _get_logger():
    """Get or create the module logger."""
    global _logger
    if _logger is None:
        from src.utils.logging_system import get_social_logger as _factory
        _logger = _factory()
    return _logger


def _log_info(msg: str):
    _get_logger().info(msg)


def _log_warning(msg: str):
    _get_logger().warning(msg)


def _log_error(msg: str):
    _get_logger().error(msg)


@dataclass
class PostContent:
    """Content to be posted."""
    file_path: str
    content_type: str  # 'image' or 'video'
    caption: str = ""
    alt_text: str = ""


@dataclass
class PostResult:
    """Result of a post operation."""
    platform: str
    post_id: str
    success: bool
    message: str
    permalink: Optional[str] = None
    timestamp: Optional[str] = None


class SocialMediaPoster:
    """Posts content to social media platforms."""

    SUPPORTED_PLATFORMS = ['facebook', 'instagram', 'tiktok']
    IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    VIDEO_EXTENSIONS = ['.mp4', '.mov', '.avi', '.webm']

    def __init__(self):
        self.config = get_config()
        self.caption_generator = CaptionGenerator()
        self._setup_paths()

    def _setup_paths(self):
        """Setup content paths."""
        self.images_dir = Path(self.config.content.images_path)
        self.videos_dir = Path(self.config.content.videos_path)

        # Ensure directories exist
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)

    def scan_content(self) -> List[PostContent]:
        """Scan for available content files."""
        content_list = []

        # Scan images
        for ext in self.IMAGE_EXTENSIONS:
            for file_path in self.images_dir.glob(f'*{ext}'):
                if not file_path.name.startswith('.'):
                    content_list.append(PostContent(
                        file_path=str(file_path),
                        content_type='image',
                        caption="",
                        alt_text=file_path.stem.replace('_', ' ').title()
                    ))

        # Scan videos
        for ext in self.VIDEO_EXTENSIONS:
            for file_path in self.videos_dir.glob(f'*{ext}'):
                if not file_path.name.startswith('.'):
                    content_list.append(PostContent(
                        file_path=str(file_path),
                        content_type='video',
                        caption="",
                        alt_text=file_path.stem.replace('_', ' ').title()
                    ))

        _log_info(f"Found {len(content_list)} content files")
        return content_list

    def get_random_content(self) -> Optional[PostContent]:
        """Get random content for posting."""
        content = self.scan_content()
        if content:
            return random.choice(content)
        return None

    def generate_caption(
        self,
        content: PostContent,
        platform: str
    ) -> str:
        """Generate platform-specific caption."""
        caption = self.caption_generator.generate(
            content_type=content.content_type,
            platform=platform
        )
        return caption.text

    def post_to_facebook(
        self,
        content: PostContent,
        caption: Optional[str] = None,
        schedule: bool = False
    ) -> PostResult:
        """Post content to Facebook Page."""
        meta_api = get_meta_api()

        if not meta_api or not meta_api.page_access_token:
            _log_warning("Facebook API not configured")
            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message='Facebook API not configured'
            )

        try:
            caption = caption or self.generate_caption(content, 'facebook')

            if content.content_type == 'image':
                post = meta_api.create_page_post(
                    message=caption,
                    image_path=content.file_path
                )
            else:
                # For videos, we'll create a text post with link
                post = meta_api.create_page_post(
                    message=caption,
                    link=None
                )

            if post:
                _log_info(f"Posted to Facebook: {post.post_id}")
                return PostResult(
                    platform='facebook',
                    post_id=post.post_id,
                    success=True,
                    message='Posted successfully',
                    permalink=post.permalink_url,
                    timestamp=post.created_time
                )

            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message='Failed to create post'
            )

        except Exception as e:
            _log_error(f"Facebook posting failed: {e}")
            return PostResult(
                platform='facebook',
                post_id='',
                success=False,
                message=str(e)
            )

    def post_to_instagram(
        self,
        content: PostContent,
        caption: Optional[str] = None
    ) -> PostResult:
        """Post content to Instagram."""
        meta_api = get_meta_api()

        if not meta_api or not meta_api.instagram_access_token:
            _log_warning("Instagram API not configured")
            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message='Instagram API not configured'
            )

        try:
            caption = caption or self.generate_caption(content, 'instagram')

            # For Instagram, you need to:
            # 1. Create media container
            # 2. Publish the container
            # This requires a publicly accessible image URL
            # In production, upload to CDN first

            image_url = self._get_public_image_url(content.file_path)

            if not image_url:
                return PostResult(
                    platform='instagram',
                    post_id='',
                    success=False,
                    message='Could not get public URL for image'
                )

            # Create media container
            media_id = meta_api.create_instagram_media(
                image_url=image_url,
                caption=caption
            )

            if media_id:
                # Publish
                if meta_api.publish_instagram_media(media_id):
                    _log_info(f"Posted to Instagram: {media_id}")
                    return PostResult(
                        platform='instagram',
                        post_id=media_id,
                        success=True,
                        message='Posted successfully',
                        timestamp=datetime.now().isoformat()
                    )

            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message='Failed to publish to Instagram'
            )

        except Exception as e:
            _log_error(f"Instagram posting failed: {e}")
            return PostResult(
                platform='instagram',
                post_id='',
                success=False,
                message=str(e)
            )

    def post_to_tiktok(
        self,
        content: PostContent,
        caption: Optional[str] = None
    ) -> PostResult:
        """Post content to TikTok."""
        tiktok_api = get_tiktok_api()

        if not tiktok_api:
            _log_warning("TikTok API not configured")
            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message='TikTok API not configured'
            )

        if content.content_type != 'video':
            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message='TikTok requires video content'
            )

        try:
            caption = caption or self.generate_caption(content, 'tiktok')
            # Truncate for TikTok limit
            title = caption[:100]

            video_id = tiktok_api.upload_video(
                file_path=content.file_path,
                title=title
            )

            if video_id:
                _log_info(f"Posted to TikTok: {video_id}")
                return PostResult(
                    platform='tiktok',
                    post_id=video_id,
                    success=True,
                    message='Posted successfully',
                    timestamp=datetime.now().isoformat()
                )

            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message='Failed to upload to TikTok'
            )

        except Exception as e:
            _log_error(f"TikTok posting failed: {e}")
            return PostResult(
                platform='tiktok',
                post_id='',
                success=False,
                message=str(e)
            )

    def _get_public_image_url(self, file_path: str) -> Optional[str]:
        """Get publicly accessible URL for image (requires CDN upload in production)."""
        # In production, upload to CDN and return public URL
        # For now, return placeholder
        file_name = Path(file_path).name
        return f"https://cdn.example.com/uploads/{file_name}"

    def post_multi_platform(
        self,
        content: PostContent,
        platforms: Optional[List[str]] = None
    ) -> List[PostResult]:
        """Post content to multiple platforms."""
        if platforms is None:
            platforms = self.SUPPORTED_PLATFORMS

        results = []

        for platform in platforms:
            if platform == 'facebook':
                results.append(self.post_to_facebook(content))
            elif platform == 'instagram':
                results.append(self.post_to_instagram(content))
            elif platform == 'tiktok':
                results.append(self.post_to_tiktok(content))

        successful = sum(1 for r in results if r.success)
        _log_info(f"Multi-platform post: {successful}/{len(results)} successful")

        return results


class AutoPoster:
    """Automated posting with scheduling."""

    def __init__(self):
        self.poster = SocialMediaPoster()
        self.posted_files: set = set()

    def run_scheduled_post(self) -> List[PostResult]:
        """Run a scheduled post to all platforms."""
        content = self.poster.get_random_content()

        if not content:
            _log_warning("No content available for posting")
            return []

        # Avoid repeating same content
        while content.file_path in self.posted_files:
            content = self.poster.get_random_content()
            if not content:
                break

        if content:
            self.posted_files.add(content.file_path)
            # Keep set manageable
            if len(self.posted_files) > 100:
                self.posted_files = set(list(self.posted_files)[-50:])

        return self.poster.post_multi_platform(content)


# Singleton instances
_poster_instance: Optional[SocialMediaPoster] = None
_auto_poster_instance: Optional[AutoPoster] = None


def get_poster() -> SocialMediaPoster:
    """Get poster singleton."""
    global _poster_instance
    if _poster_instance is None:
        _poster_instance = SocialMediaPoster()
    return _poster_instance


def get_auto_poster() -> AutoPoster:
    """Get auto poster singleton."""
    global _auto_poster_instance
    if _auto_poster_instance is None:
        _auto_poster_instance = AutoPoster()
    return _auto_poster_instance

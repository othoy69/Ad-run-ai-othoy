"""
Video Gallery for Landing Page.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.utils.logging_system import get_logger

logger = get_logger('MetaAdsAI.landing')


@dataclass
class Video:
    """Video item for gallery."""
    id: str
    title: str
    title_bn: str
    thumbnail_url: str
    video_url: str
    category: str
    duration: int  # seconds
    views: int = 0
    featured: bool = False
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'title_bn': self.title_bn,
            'thumbnail_url': self.thumbnail_url,
            'video_url': self.video_url,
            'category': self.category,
            'duration': self.duration,
            'views': self.views,
            'featured': self.featured,
            'created_at': self.created_at
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Video':
        return cls(
            id=data['id'],
            title=data['title'],
            title_bn=data.get('title_bn', ''),
            thumbnail_url=data['thumbnail_url'],
            video_url=data['video_url'],
            category=data['category'],
            duration=data['duration'],
            views=data.get('views', 0),
            featured=data.get('featured', False),
            created_at=data.get('created_at', '')
        )


class VideoGallery:
    """Video gallery manager."""

    def __init__(self, data_dir: str = "./data/gallery"):
        self.data_dir = Path(data_dir)
        self.videos_file = self.data_dir / "videos.json"
        self._videos: dict = {}
        self._load()

    def _load(self):
        """Load videos from file."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.videos_file.exists():
            try:
                with open(self.videos_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data.get('videos', []):
                        video = Video.from_dict(item)
                        self._videos[video.id] = video
                logger.info(f"Loaded {len(self._videos)} videos")
            except Exception as e:
                logger.error(f"Failed to load videos: {e}")

    def _save(self):
        """Save videos to file."""
        with open(self.videos_file, 'w', encoding='utf-8') as f:
            json.dump({
                'videos': [v.to_dict() for v in self._videos.values()]
            }, f, ensure_ascii=False, indent=2)

    def get_all_videos(self) -> List[Video]:
        """Get all videos."""
        return list(self._videos.values())

    def get_video(self, video_id: str) -> Optional[Video]:
        """Get video by ID."""
        return self._videos.get(video_id)

    def get_videos_by_category(self, category: str) -> List[Video]:
        """Get videos by category."""
        return [v for v in self._videos.values() if v.category == category]

    def get_featured_videos(self) -> List[Video]:
        """Get featured videos."""
        return [v for v in self._videos.values() if v.featured]

    def add_video(self, video: Video) -> bool:
        """Add a new video."""
        video.created_at = video.created_at or datetime.now().isoformat()
        self._videos[video.id] = video
        self._save()
        logger.info(f"Added video: {video.title}")
        return True

    def update_video(self, video_id: str, updates: dict) -> bool:
        """Update a video."""
        if video_id not in self._videos:
            return False

        video = self._videos[video_id]
        for key, value in updates.items():
            if hasattr(video, key):
                setattr(video, key, value)

        self._videos[video_id] = video
        self._save()
        return True

    def delete_video(self, video_id: str) -> bool:
        """Delete a video."""
        if video_id in self._videos:
            del self._videos[video_id]
            self._save()
            return True
        return False

    def increment_views(self, video_id: str):
        """Increment video view count."""
        if video_id in self._videos:
            self._videos[video_id].views += 1
            self._save()


# Singleton
_gallery_instance: Optional[VideoGallery] = None


def get_video_gallery() -> VideoGallery:
    """Get video gallery singleton."""
    global _gallery_instance
    if _gallery_instance is None:
        _gallery_instance = VideoGallery()
    return _gallery_instance

"""
Tests for MetaAdsAI Social Media Module.
"""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from src.social.automation import SocialAutomationEngine, Content
from src.social.poster import SocialMediaPoster, PostContent
from src.creative_lab.caption_generator import CaptionGenerator


class TestSocialAutomationEngine:
    """Tests for Social Automation Engine."""

    @patch('src.social.automation.get_config')
    @patch('src.social.automation.get_meta_api')
    @patch('src.social.automation.get_tiktok_api')
    def test_engine_initialization(self, mock_tiktok, mock_meta, mock_config):
        """Test engine initializes correctly."""
        mock_config.return_value.content.images_path = "./assets/images"
        mock_config.return_value.content.videos_path = "./assets/videos"
        mock_config.return_value.content.caption_templates_path = "./config/captions"

        engine = SocialAutomationEngine()

        assert engine.images_path == Path("./assets/images")
        assert engine.videos_path == Path("./assets/videos")

    @patch('src.social.automation.get_config')
    @patch('src.social.automation.get_meta_api')
    @patch('src.social.automation.get_tiktok_api')
    def test_get_available_content(self, mock_tiktok, mock_meta, mock_config):
        """Test content scanning."""
        mock_config.return_value.content.images_path = "./assets/images"
        mock_config.return_value.content.videos_path = "./assets/videos"
        mock_config.return_value.content.caption_templates_path = "./config/captions"

        engine = SocialAutomationEngine()
        content = engine.get_available_content()

        assert isinstance(content, list)


class TestCaptionGenerator:
    """Tests for Caption Generator."""

    @patch('src.creative_lab.caption_generator.get_config')
    def test_generate_caption(self, mock_config):
        """Test caption generation."""
        mock_config.return_value.content.caption_templates_path = "./config/captions"

        generator = CaptionGenerator()

        caption = generator.generate(
            content_type='image',
            platform='facebook'
        )

        assert caption.text is not None
        assert len(caption.hashtags) > 0
        assert caption.emoji_count >= 0

    @patch('src.creative_lab.caption_generator.get_config')
    def test_generate_batch(self, mock_config):
        """Test batch caption generation."""
        mock_config.return_value.content.caption_templates_path = "./config/captions"

        generator = CaptionGenerator()

        captions = generator.generate_batch(count=5, content_type='image')

        assert len(captions) == 5
        assert all(c.text for c in captions)

    @patch('src.creative_lab.caption_generator.get_config')
    def test_platform_specific_captions(self, mock_config):
        """Test platform-specific caption variations."""
        mock_config.return_value.content.caption_templates_path = "./config/captions"

        generator = CaptionGenerator()

        fb_caption = generator.generate_for_platform('facebook', 'image')
        ig_caption = generator.generate_for_platform('instagram', 'image')
        tt_caption = generator.generate_for_platform('tiktok', 'video')

        assert fb_caption.text is not None
        assert ig_caption.text is not None
        assert tt_caption.text is not None

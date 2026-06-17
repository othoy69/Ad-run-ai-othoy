"""
Caption Generator for MetaAdsAI
Generates AI-powered captions for Bangladeshi expats in Saudi Arabia and UAE.
"""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from src.config import get_config
from src.utils.logging_system import get_logger

logger = get_logger('MetaAdsAI.creative')


@dataclass
class Caption:
    """Generated caption."""
    text: str
    hashtags: List[str]
    emoji_count: int
    target_audience: str


class CaptionGenerator:
    """AI-powered caption generator for Bangladeshi expats."""

    # Bangladeshi expat targeting
    TARGET_COUNTRIES = ['Saudi Arabia', 'UAE', 'Dubai', 'Abu Dhabi', 'Riyadh', 'Jeddah']
    TARGET_AUDIENCE = "Bangladeshi expatriates"

    # Common themes
    THEMES = {
        'fish': [
            'Hilsha Fish', 'Rohu', 'Katli', 'Pangash',
            'Fresh Fish', 'Sea Fish', 'River Fish'
        ],
        'food': [
            'Traditional Food', 'Homemade', 'Authentic Bengali',
            'Maid Recipes', 'Ghar Ka Khana'
        ],
        'special': [
            'Festival Special', 'Eid Collection', 'Puja Special',
            'Wedding Season', 'Celebration'
        ],
        'product': [
            'Premium Quality', 'Fresh Catch', 'Farm Fresh',
            'Halal Certified', '100% Natural'
        ]
    }

    # Emoji sets
    EMOJI_SETS = {
        'fish': ['🐟', '🐠', '🦈', '🍽️', '👨‍🍳', '😋', '🇧🇩', '🇸🇦', '🇦🇪', '🛒', '✨', '🔥'],
        'food': ['🍛', '😋', '🇧🇩', '👨‍👩‍👧‍👦', '❤️', '🏠', '✨', '🔥', '🧡', '💯'],
        'special': ['🎉', '🎊', '✨', '🌟', '💫', '🎈', '🥳', '🇧🇩', '❤️', '🔥'],
        'product': ['✅', '🛡️', '✨', '💯', '🏆', '⭐', '📦', '🚚', '💯']
    }

    # CTA phrases
    CTA_PHRASES = [
        "📩 DM করুন অর্ডার করতে",
        "🛒 অর্ডার করতে WhatsApp করুন",
        "📞 কল করুন: +966XXXXXXXXX",
        "💬 WhatsApp এ মেসেজ করুন",
        "🛒 অর্ডার করতে নিচে ক্লিক করুন",
        "📲 অর্ডারের জন্য মেসেজ দিন",
        "🔥 Limited Stock! Order Now",
        "⚡ Fast Delivery Available"
    ]

    def __init__(self):
        self.config = get_config()
        self.templates_path = Path(self.config.content.caption_templates_path)
        self._load_templates()

    def _load_templates(self):
        """Load caption templates from config directory."""
        self.templates = {
            'fish': self._load_templates_from_file('fish.json'),
            'food': self._load_templates_from_file('food.json'),
            'special': self._load_templates_from_file('special.json'),
            'product': self._load_templates_from_file('product.json')
        }

        # Default templates if files not found
        if not self.templates['fish']:
            self.templates['fish'] = [
                "🐟 Fresh {fish_type} আজ এসেছে!\n\n✨ {highlight}\n\n{cta}",
                "🛒 {fish_type} - {weight}\n\n🇧🇩 বাংলাদেশ থেকে সরাসরি আনা\n\n{cta}",
                "🐟 {fish_type} - সেরা মানের!\n\n💯 Fresh & Halal\n\n📦 Home Delivery Available\n\n{cta}"
            ]

        if not self.templates['food']:
            self.templates['food'] = [
                "🍛 {dish_name} - বাড়ির রান্না!\n\n🇧🇩 Authentic Bengali Taste\n\n👨‍👩‍👧‍👦 পরিবারের জন্য পারফেক্ট\n\n{cta}",
                "😋 আজকের স্পেশাল: {dish_name}\n\n🇧🇩 মায়ের রেসিপি অনুসরণে\n\n{cta}"
            ]

        if not self.templates['special']:
            self.templates['special'] = [
                "🎉 {occasion} স্পেশাল!\n\n✨ {highlight}\n\n🛒 Limited Time Offer\n\n{cta}",
                "🔥 {occasion} Celebration!\n\n🇧🇩 Bangladeshi Style\n\n{cta}"
            ]

    def _load_templates_from_file(self, filename: str) -> List[str]:
        """Load templates from JSON file."""
        try:
            file_path = self.templates_path / filename
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('templates', [])
        except Exception as e:
            logger.warning(f"Could not load {filename}: {e}")
        return []

    def _select_theme(self, content_type: str) -> str:
        """Select theme based on content type."""
        if content_type == 'video':
            if random.random() < 0.7:
                return 'fish'  # Fish content is common
            return random.choice(['food', 'special'])
        elif content_type == 'image':
            return random.choice(['fish', 'product'])
        return 'product'

    def _generate_hashtags(
        self,
        theme: str,
        country: Optional[str] = None
    ) -> List[str]:
        """Generate relevant hashtags."""
        base_tags = [
            '#BangladeshiExpats',
            '#ExpatLife',
            '#SaudiArabia',
            '#UAE',
            '#Dubai',
            '#Riyadh'
        ]

        theme_tags = {
            'fish': [
                '#HilshaFish', '#BanglaFish', '#Ilish',
                '#FreshFish', '#FishLover', '#BengaliFood',
                '#Seafood', '#HalalFood', '#BangladeshiFood'
            ],
            'food': [
                '#BengaliFood', '#BanglaRanna', '#HomemadeFood',
                '#TraditionalFood', '#BangladeshiCuisine', '#DeshiFood'
            ],
            'special': [
                '#FestivalSpecial', '#EidFood', '#Bangladeshi',
                '#Celebration', '#PartyFood', '#Special'
            ],
            'product': [
                '#PremiumQuality', '#Halal', '#Fresh',
                '#QualityAssured', '#BestPrice', '#ValueForMoney'
            ]
        }

        tags = base_tags.copy()
        if country:
            tags.append(f'#{country.replace(" ", "")}')

        if theme in theme_tags:
            tags.extend(random.sample(theme_tags[theme], min(5, len(theme_tags[theme]))))

        # Add some random popular tags
        popular_tags = ['#Food', '#Foodie', '#FoodPorn', '#Yummy', '#Delicious']
        tags.extend(random.sample(popular_tags, 2))

        return tags[:15]  # Limit to 15 hashtags

    def _format_caption(
        self,
        template: str,
        theme: str,
        country: Optional[str] = None
    ) -> str:
        """Format a template with dynamic values."""
        replacements = {
            'fish_type': random.choice(self.THEMES['fish']),
            'highlight': random.choice([
                'সেরা মানের', 'আজই অর্ডার করুন', 'Limited Stock',
                'Fresh Arrival', 'Premium Quality', 'Best Price'
            ]),
            'cta': random.choice(self.CTA_PHRASES),
            'weight': random.choice(['1kg', '2kg', '500gm', 'Full Plate']),
            'dish_name': random.choice([
                'Fish Curry', 'Hilsha Bhuna', 'Fish Fry',
                'Traditional Bhuna', 'Maid Special'
            ]),
            'occasion': random.choice([
                'Eid', 'Puja', 'Wedding', 'Birthday', 'Party'
            ]),
            'country': country or random.choice(self.TARGET_COUNTRIES)
        }

        result = template
        for key, value in replacements.items():
            result = result.replace(f'{{{key}}}', value)

        return result

    def generate(
        self,
        content_type: str = 'image',
        platform: str = 'facebook',
        theme: Optional[str] = None,
        country: Optional[str] = None,
        include_hashtags: bool = True
    ) -> Caption:
        """Generate a caption for the given content."""
        if theme is None:
            theme = self._select_theme(content_type)

        # Get templates for theme
        templates = self.templates.get(theme, self.templates['product'])

        if not templates:
            templates = ["Fresh products available! {cta}"]

        # Select random template
        template = random.choice(templates)

        # Format caption
        caption_text = self._format_caption(template, theme, country)

        # Generate hashtags
        if include_hashtags:
            hashtags = self._generate_hashtags(theme, country)
            hashtag_str = '\n\n' + ' '.join(hashtags)
            caption_text += hashtag_str

        # Count emojis
        emoji_count = sum(1 for char in caption_text if ord(char) > 127000)

        return Caption(
            text=caption_text,
            hashtags=self._generate_hashtags(theme, country),
            emoji_count=emoji_count,
            target_audience=self.TARGET_AUDIENCE
        )

    def generate_batch(
        self,
        count: int = 5,
        content_type: str = 'image',
        platform: str = 'facebook'
    ) -> List[Caption]:
        """Generate multiple captions."""
        return [
            self.generate(content_type=content_type, platform=platform)
            for _ in range(count)
        ]

    def generate_for_platform(
        self,
        platform: str,
        content_type: str = 'image'
    ) -> Caption:
        """Generate platform-specific caption."""
        base_caption = self.generate(content_type=content_type, platform=platform)

        # Adjust for platform
        if platform == 'instagram':
            # Instagram prefers more emojis and hashtags
            base_caption.text += '\n\n✨ Follow for more! 🇧🇩'
        elif platform == 'tiktok':
            # TikTok prefers shorter captions with trending sounds
            base_caption.text = base_caption.text[:150] + '...'
        elif platform == 'facebook':
            # Facebook can be longer
            base_caption.text += '\n\n❤️ Like & Share if you love it!'

        return base_caption

    def save_templates(self, theme: str, templates: List[str]):
        """Save custom templates to file."""
        file_path = self.templates_path / f'{theme}.json'
        self.templates_path.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump({'templates': templates}, f, ensure_ascii=False, indent=2)

        self.templates[theme] = templates
        logger.info(f"Saved {len(templates)} templates for {theme}")


# Singleton instance
_caption_generator_instance: Optional[CaptionGenerator] = None


def get_caption_generator() -> CaptionGenerator:
    """Get or create caption generator singleton."""
    global _caption_generator_instance
    if _caption_generator_instance is None:
        _caption_generator_instance = CaptionGenerator()
    return _caption_generator_instance

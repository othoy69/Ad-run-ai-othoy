"""
Configuration Loader for MetaAdsAI
Loads configuration from environment variables and config files.
"""

import os
import sys
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field


def _print_info(msg: str):
    """Print info message to stderr (avoid logging during init)."""
    print(f"[ConfigLoader] {msg}", file=sys.stderr)


class MetaConfig(BaseModel):
    """Meta Marketing API configuration."""
    access_token: str = ""
    ad_account_id: str = ""
    app_id: str = ""
    app_secret: str = ""
    page_access_token: str = ""
    page_id: str = ""
    instagram_business_account_id: str = ""
    instagram_access_token: str = ""


class TikTokConfig(BaseModel):
    """TikTok Marketing API configuration."""
    access_token: str = ""
    app_id: str = ""
    app_secret: str = ""
    advertiser_id: str = ""


class WhatsAppConfig(BaseModel):
    """WhatsApp Business API configuration."""
    business_account_id: str = ""
    phone_number_id: str = ""
    access_token: str = ""
    api_version: str = "v18.0"


class GoogleSheetsConfig(BaseModel):
    """Google Sheets configuration."""
    credentials_file: str = "./config/google_credentials.json"
    spreadsheet_id: str = ""


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = "INFO"
    file: str = "./logs/app.log"
    format: str = "json"
    enable_console: bool = True


class ContentConfig(BaseModel):
    """Content configuration."""
    images_path: str = "./assets/images"
    videos_path: str = "./assets/videos"
    caption_templates_path: str = "./config/captions"


class ScheduleConfig(BaseModel):
    """Scheduling configuration."""
    posting_times: List[str] = Field(default_factory=lambda: ["09:00", "15:00", "21:00"])
    timezone: str = "Asia/Dhaka"


class Config(BaseModel):
    """Main configuration model."""
    environment: str = "development"
    meta: MetaConfig = Field(default_factory=MetaConfig)
    tiktok: TikTokConfig = Field(default_factory=TikTokConfig)
    whatsapp: WhatsAppConfig = Field(default_factory=WhatsAppConfig)
    google_sheets: GoogleSheetsConfig = Field(default_factory=GoogleSheetsConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    content: ContentConfig = Field(default_factory=ContentConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)


class ConfigLoader:
    """Configuration loader with environment variable support."""

    _config: Config | None = None
    _initialized: bool = False

    @classmethod
    def load(cls, env_file: str = ".env") -> Config:
        """Load configuration from environment and .env file."""
        if cls._config is not None:
            return cls._config

        # Load .env file if exists
        env_path = Path(env_file)
        if env_path.exists():
            load_dotenv(env_path)
            cls._initialized = True

        # Build config from environment variables
        cls._config = Config(
            environment=os.getenv('ENVIRONMENT', 'development'),
            meta=MetaConfig(
                access_token=os.getenv('META_ACCESS_TOKEN', ''),
                ad_account_id=os.getenv('META_AD_ACCOUNT_ID', ''),
                app_id=os.getenv('META_APP_ID', ''),
                app_secret=os.getenv('META_APP_SECRET', ''),
                page_access_token=os.getenv('FACEBOOK_PAGE_ACCESS_TOKEN', ''),
                page_id=os.getenv('FACEBOOK_PAGE_ID', ''),
                instagram_business_account_id=os.getenv('INSTAGRAM_BUSINESS_ACCOUNT_ID', ''),
                instagram_access_token=os.getenv('INSTAGRAM_ACCESS_TOKEN', ''),
            ),
            tiktok=TikTokConfig(
                access_token=os.getenv('TIKTOK_ACCESS_TOKEN', ''),
                app_id=os.getenv('TIKTOK_APP_ID', ''),
                app_secret=os.getenv('TIKTOK_APP_SECRET', ''),
                advertiser_id=os.getenv('TIKTOK_ADVERTISER_ID', ''),
            ),
            whatsapp=WhatsAppConfig(
                business_account_id=os.getenv('WHATSAPP_BUSINESS_ACCOUNT_ID', ''),
                phone_number_id=os.getenv('WHATSAPP_PHONE_NUMBER_ID', ''),
                access_token=os.getenv('WHATSAPP_ACCESS_TOKEN', ''),
                api_version=os.getenv('WHATSAPP_API_VERSION', 'v18.0'),
            ),
            google_sheets=GoogleSheetsConfig(
                credentials_file=os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', './config/google_credentials.json'),
                spreadsheet_id=os.getenv('GOOGLE_SHEETS_SPREADSHEET_ID', ''),
            ),
            logging=LoggingConfig(
                level=os.getenv('LOG_LEVEL', 'INFO'),
                file=os.getenv('LOG_FILE', './logs/app.log'),
                format=os.getenv('LOG_FORMAT', 'json'),
                enable_console=os.getenv('LOG_ENABLE_CONSOLE', 'true').lower() == 'true',
            ),
            content=ContentConfig(
                images_path=os.getenv('CONTENT_IMAGES_PATH', './assets/images'),
                videos_path=os.getenv('CONTENT_VIDEOS_PATH', './assets/videos'),
                caption_templates_path=os.getenv('CAPTION_TEMPLATES_PATH', './config/captions'),
            ),
            schedule=ScheduleConfig(
                posting_times=os.getenv('POSTING_TIMES', '09:00,15:00,21:00').split(','),
                timezone=os.getenv('TIMEZONE', 'Asia/Dhaka'),
            ),
        )

        return cls._config

    @classmethod
    def reload(cls) -> Config:
        """Reload configuration from environment."""
        cls._config = None
        cls._initialized = False
        return cls.load()

    @classmethod
    def get(cls) -> Config:
        """Get current configuration, loading if necessary."""
        if cls._config is None:
            return cls.load()
        return cls._config

    @classmethod
    def is_initialized(cls) -> bool:
        """Check if configuration has been loaded."""
        return cls._initialized


# Convenience functions
def load_config(env_file: str = ".env") -> Config:
    """Load configuration from file."""
    return ConfigLoader.load(env_file)


def get_config() -> Config:
    """Get current configuration."""
    return ConfigLoader.get()


def reload_config() -> Config:
    """Reload configuration."""
    return ConfigLoader.reload()

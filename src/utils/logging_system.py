"""
Logging System for MetaAdsAI
Centralized logging with structured output, file rotation, and multiple handlers.
"""

import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Optional

from pythonjsonlogger import jsonlogger

# Lazy import to avoid circular import
_config = None


def _get_config():
    """Lazy config getter to avoid circular import."""
    global _config
    if _config is None:
        from src.config.loader import get_config as _get_config_func
        _config = _get_config_func
    return _config


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""

    def add_fields(self, log_record, record, message_dict):
        super().add_fields(log_record, record, message_dict)
        log_record['timestamp'] = datetime.now().isoformat()
        log_record['level'] = record.levelname
        log_record['logger'] = record.name
        log_record['service'] = 'MetaAdsAI'


class ColoredFormatter(logging.Formatter):
    """Colored console formatter for development."""

    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'

    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)


class Logger:
    """Centralized logger factory for MetaAdsAI."""

    _instances = {}
    _initialized = False

    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(name)

    @classmethod
    def initialize(cls, config: Optional[dict] = None):
        """Initialize the logging system with configuration."""
        if cls._initialized:
            return

        if config is None:
            config = _get_config()()

        # Support both dict and Config object
        if isinstance(config, dict):
            log_level = config.get('logging', {}).get('level', 'INFO')
            log_file = config.get('logging', {}).get('file', './logs/app.log')
            log_format = config.get('logging', {}).get('format', 'json')
            enable_console = config.get('logging', {}).get('enable_console', True)
        else:
            # Config is a Pydantic model
            log_level = config.logging.level if config.logging else 'INFO'
            log_file = config.logging.file if config.logging else './logs/app.log'
            log_format = config.logging.format if config.logging else 'json'
            enable_console = config.logging.enable_console if config.logging else True

        # Create logs directory
        log_dir = Path(log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        # Root logger configuration
        root_logger = logging.getLogger('MetaAdsAI')
        root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
        root_logger.handlers.clear()

        # Console handler
        if enable_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.DEBUG)

            if log_format == 'json':
                formatter = CustomJsonFormatter(
                    '%(timestamp)s %(level)s %(name)s %(message)s'
                )
            else:
                formatter = ColoredFormatter(
                    '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )

            console_handler.setFormatter(formatter)
            root_logger.addHandler(console_handler)

        # File handler with rotation
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)

        if log_format == 'json':
            file_formatter = CustomJsonFormatter(
                '%(timestamp)s %(level)s %(name)s %(message)s'
            )
        else:
            file_formatter = logging.Formatter(
                '%(asctime)s | %(levelname)s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )

        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)

        # Daily rotating handler for reports
        daily_handler = TimedRotatingFileHandler(
            log_file.replace('.log', '_daily.log'),
            when='midnight',
            interval=1,
            backupCount=30,
            encoding='utf-8'
        )
        daily_handler.setLevel(logging.INFO)
        daily_handler.setFormatter(file_formatter)
        root_logger.addHandler(daily_handler)

        cls._initialized = True

        # Log initialization
        root_logger.info('Logging system initialized', extra={
            'log_level': log_level,
            'log_file': log_file,
            'log_format': log_format
        })

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Get or create a logger instance."""
        if not cls._initialized:
            cls.initialize()

        if name not in cls._instances:
            cls._instances[name] = Logger(name)

        return cls._instances[name].logger


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get a logger."""
    return Logger.get_logger(name)


# Specialized loggers for different components
def get_api_logger():
    """Logger for API operations."""
    return get_logger('MetaAdsAI.api')


def get_social_logger():
    """Logger for social media operations."""
    return get_logger('MetaAdsAI.social')


def get_analytics_logger():
    """Logger for analytics operations."""
    return get_logger('MetaAdsAI.analytics')


def get_ai_logger():
    """Logger for AI operations."""
    return get_logger('MetaAdsAI.ai')


def get_scheduler_logger():
    """Logger for scheduler operations."""
    return get_logger('MetaAdsAI.scheduler')

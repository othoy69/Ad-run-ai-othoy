"""
API module for MetaAdsAI.
"""

from src.api.meta_api import MetaMarketingAPI, get_meta_api
from src.api.google_sheets import GoogleSheetsConnector, get_sheets
from src.api.tiktok_api import TikTokMarketingAPI, get_tiktok_api
from src.api.whatsapp_api import WhatsAppBusinessAPI, get_whatsapp_api

__all__ = [
    'MetaMarketingAPI',
    'get_meta_api',
    'GoogleSheetsConnector',
    'get_sheets',
    'TikTokMarketingAPI',
    'get_tiktok_api',
    'WhatsAppBusinessAPI',
    'get_whatsapp_api',
]

"""
Landing Page Module for MetaAdsAI - Phase 3 Complete.
"""

from src.landing_page.catalog import ProductCatalog, Product, Category, get_catalog
from src.landing_page.video_gallery import VideoGallery, Video, get_video_gallery
from src.landing_page.order_handler import OrderManager, Order, get_order_manager
from src.landing_page.server import create_app, run_server

__all__ = [
    # Catalog
    'ProductCatalog',
    'Product',
    'Category',
    'get_catalog',
    # Video Gallery
    'VideoGallery',
    'Video',
    'get_video_gallery',
    # Order Handler
    'OrderManager',
    'Order',
    'get_order_manager',
    # Server
    'create_app',
    'run_server',
]

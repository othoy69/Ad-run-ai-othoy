"""
Tests for MetaAdsAI Landing Page Module.
"""

import pytest
import tempfile
import os

from src.landing_page.catalog import ProductCatalog, Product
from src.landing_page.video_gallery import VideoGallery, Video
from src.landing_page.order_handler import OrderManager


class TestProductCatalog:
    """Tests for Product Catalog."""

    def test_catalog_initialization(self):
        """Test catalog initializes with temp directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = ProductCatalog(data_dir=tmpdir)

            assert catalog.data_dir.exists()
            assert isinstance(catalog.get_all_products(), list)

    def test_add_product(self):
        """Test adding a product."""
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = ProductCatalog(data_dir=tmpdir)

            product = Product(
                id='test_1',
                name='Test Fish',
                name_bn='টেস্ট মাছ',
                category='hilsha',
                price=100.0,
                price_unit='kg',
                image_url='https://example.com/fish.jpg'
            )

            result = catalog.add_product(product)

            assert result is True
            assert len(catalog.get_all_products()) == 1

    def test_get_product(self):
        """Test getting a product."""
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = ProductCatalog(data_dir=tmpdir)

            product = Product(
                id='test_1',
                name='Test Fish',
                name_bn='টেস্ট মাছ',
                category='hilsha',
                price=100.0,
                price_unit='kg',
                image_url='https://example.com/fish.jpg'
            )

            catalog.add_product(product)

            retrieved = catalog.get_product('test_1')

            assert retrieved is not None
            assert retrieved.name == 'Test Fish'

    def test_update_product(self):
        """Test updating a product."""
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = ProductCatalog(data_dir=tmpdir)

            product = Product(
                id='test_1',
                name='Test Fish',
                name_bn='টেস্ট মাছ',
                category='hilsha',
                price=100.0,
                price_unit='kg',
                image_url='https://example.com/fish.jpg'
            )

            catalog.add_product(product)
            catalog.update_product('test_1', {'price': 150.0, 'featured': True})

            updated = catalog.get_product('test_1')

            assert updated.price == 150.0
            assert updated.featured is True

    def test_delete_product(self):
        """Test deleting a product."""
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = ProductCatalog(data_dir=tmpdir)

            product = Product(
                id='test_1',
                name='Test Fish',
                name_bn='টেস্ট মাছ',
                category='hilsha',
                price=100.0,
                price_unit='kg',
                image_url='https://example.com/fish.jpg'
            )

            catalog.add_product(product)
            result = catalog.delete_product('test_1')

            assert result is True
            assert len(catalog.get_all_products()) == 0


class TestVideoGallery:
    """Tests for Video Gallery."""

    def test_gallery_initialization(self):
        """Test gallery initializes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            gallery = VideoGallery(data_dir=tmpdir)

            assert gallery.data_dir.exists()

    def test_add_video(self):
        """Test adding a video."""
        with tempfile.TemporaryDirectory() as tmpdir:
            gallery = VideoGallery(data_dir=tmpdir)

            video = Video(
                id='video_1',
                title='Test Video',
                title_bn='টেস্ট ভিডিও',
                thumbnail_url='https://example.com/thumb.jpg',
                video_url='https://example.com/video.mp4',
                category='fish',
                duration=120
            )

            result = gallery.add_video(video)

            assert result is True
            assert len(gallery.get_all_videos()) == 1


class TestOrderManager:
    """Tests for Order Manager."""

    def test_order_initialization(self):
        """Test order manager initializes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = OrderManager(whatsapp_number='966500000000', data_dir=tmpdir)

            assert manager.whatsapp_number == '966500000000'

    def test_create_whatsapp_link(self):
        """Test WhatsApp link generation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = OrderManager(whatsapp_number='966500000000', data_dir=tmpdir)

            link = manager.create_whatsapp_link('prod_1', 'Hilsha Fish', '100 SAR')

            assert 'wa.me' in link
            assert '966500000000' in link
            assert 'Hilsha' in link and 'Fish' in link

    def test_create_order(self):
        """Test order creation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = OrderManager(whatsapp_number='966500000000', data_dir=tmpdir)

            order = manager.create_order(
                customer_name='Ahmed Khan',
                customer_phone='+966501234567',
                items=[{'name': 'Hilsha', 'quantity': 2, 'price': '200 SAR'}],
                total=200.0
            )

            assert order.id.startswith('ORD-')
            assert order.customer_name == 'Ahmed Khan'
            assert order.status == 'pending'

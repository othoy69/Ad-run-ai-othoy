"""
Landing Page Server for MetaAdsAI
Serves the mobile-first landing page and admin panel.
"""

import json
from pathlib import Path
from typing import Optional

from flask import Flask, render_template, jsonify, request, send_from_directory

from src.config import get_config
from src.landing_page.catalog import ProductCatalog, get_catalog
from src.landing_page.video_gallery import VideoGallery, get_video_gallery
from src.landing_page.order_handler import OrderManager, get_order_manager
from src.utils.logging_system import get_logger

logger = get_logger('MetaAdsAI.landing')


def create_app() -> Flask:
    """Create and configure Flask app for landing page."""
    app = Flask(
        __name__,
        template_folder='templates',
        static_folder='../assets'
    )

    config = get_config()

    # Initialize managers
    catalog = get_catalog()
    gallery = get_video_gallery()
    order_manager = get_order_manager()

    # ============ Public Routes ============

    @app.route('/')
    def index():
        """Landing page."""
        return render_template('index.html')

    @app.route('/admin')
    def admin():
        """Admin panel."""
        return render_template('admin.html')

    # ============ API Routes ============

    # Products API
    @app.route('/api/products')
    def get_products():
        """Get all products."""
        products = catalog.get_all_products()
        return jsonify({
            'products': [p.to_dict() for p in products]
        })

    @app.route('/api/products/<product_id>')
    def get_product(product_id):
        """Get single product."""
        product = catalog.get_product(product_id)
        if product:
            return jsonify(product.to_dict())
        return jsonify({'error': 'Product not found'}), 404

    @app.route('/api/products/category/<category>')
    def get_products_by_category(category):
        """Get products by category."""
        products = catalog.get_products_by_category(category)
        return jsonify({
            'products': [p.to_dict() for p in products]
        })

    @app.route('/api/products/featured')
    def get_featured_products():
        """Get featured products."""
        products = catalog.get_featured_products()
        return jsonify({
            'products': [p.to_dict() for p in products]
        })

    # Categories API
    @app.route('/api/categories')
    def get_categories():
        """Get all categories."""
        categories = catalog.get_all_categories()
        return jsonify({
            'categories': [
                {
                    'id': c.id,
                    'name': c.name,
                    'name_bn': c.name_bn,
                    'icon': c.icon,
                    'product_count': c.product_count
                }
                for c in categories
            ]
        })

    # Videos API
    @app.route('/api/videos')
    def get_videos():
        """Get all videos."""
        videos = gallery.get_all_videos()
        return jsonify({
            'videos': [v.to_dict() for v in videos]
        })

    @app.route('/api/videos/<video_id>')
    def get_video(video_id):
        """Get single video."""
        video = gallery.get_video(video_id)
        if video:
            gallery.increment_views(video_id)
            return jsonify(video.to_dict())
        return jsonify({'error': 'Video not found'}), 404

    # Orders API
    @app.route('/api/orders', methods=['POST'])
    def create_order():
        """Create new order."""
        data = request.get_json()

        order = order_manager.create_order(
            customer_name=data.get('customer_name', ''),
            customer_phone=data.get('customer_phone', ''),
            items=data.get('items', []),
            total=data.get('total', 0),
            notes=data.get('notes', '')
        )

        return jsonify({
            'success': True,
            'order': order.to_dict()
        })

    @app.route('/api/orders')
    def get_orders():
        """Get all orders."""
        orders = order_manager.get_all_orders()
        return jsonify({
            'orders': [o.to_dict() for o in orders]
        })

    @app.route('/api/orders/<order_id>')
    def get_order(order_id):
        """Get single order."""
        order = order_manager.get_order(order_id)
        if order:
            return jsonify(order.to_dict())
        return jsonify({'error': 'Order not found'}), 404

    @app.route('/api/orders/<order_id>/status', methods=['PUT'])
    def update_order_status(order_id):
        """Update order status."""
        data = request.get_json()
        status = data.get('status')

        if order_manager.update_order_status(order_id, status):
            return jsonify({'success': True})
        return jsonify({'error': 'Order not found'}), 404

    # WhatsApp Link API
    @app.route('/api/whatsapp/order')
    def get_whatsapp_order_link():
        """Generate WhatsApp order link."""
        product_id = request.args.get('product_id')
        product_name = request.args.get('product_name', 'Product')
        price = request.args.get('price', '')

        link = order_manager.create_whatsapp_link(product_id, product_name, price)
        return jsonify({'link': link})

    # ============ Admin API ============

    @app.route('/api/admin/products', methods=['POST'])
    def admin_add_product():
        """Add new product (admin)."""
        data = request.get_json()

        from src.landing_page.catalog import Product
        product = Product.from_dict(data)
        catalog.add_product(product)

        return jsonify({'success': True, 'product': product.to_dict()})

    @app.route('/api/admin/products/<product_id>', methods=['PUT'])
    def admin_update_product(product_id):
        """Update product (admin)."""
        data = request.get_json()
        catalog.update_product(product_id, data)
        return jsonify({'success': True})

    @app.route('/api/admin/products/<product_id>', methods=['DELETE'])
    def admin_delete_product(product_id):
        """Delete product (admin)."""
        if catalog.delete_product(product_id):
            return jsonify({'success': True})
        return jsonify({'error': 'Product not found'}), 404

    @app.route('/api/admin/videos', methods=['POST'])
    def admin_add_video():
        """Add new video (admin)."""
        data = request.get_json()

        from src.landing_page.video_gallery import Video
        video = Video.from_dict(data)
        gallery.add_video(video)

        return jsonify({'success': True, 'video': video.to_dict()})

    @app.route('/api/admin/videos/<video_id>', methods=['PUT'])
    def admin_update_video(video_id):
        """Update video (admin)."""
        data = request.get_json()
        gallery.update_video(video_id, data)
        return jsonify({'success': True})

    @app.route('/api/admin/videos/<video_id>', methods=['DELETE'])
    def admin_delete_video(video_id):
        """Delete video (admin)."""
        if gallery.delete_video(video_id):
            return jsonify({'success': True})
        return jsonify({'error': 'Video not found'}), 404

    # ============ Dashboard Stats API ============

    @app.route('/api/stats')
    def get_stats():
        """Get dashboard stats."""
        orders = order_manager.get_all_orders()
        products = catalog.get_all_products()

        total_revenue = sum(o.total for o in orders)
        pending_orders = len(order_manager.get_orders_by_status('pending'))

        return jsonify({
            'total_products': len(products),
            'total_orders': len(orders),
            'total_revenue': total_revenue,
            'pending_orders': pending_orders,
            'in_stock_products': len([p for p in products if p.in_stock])
        })

    logger.info("Landing page app created")
    return app


# Standalone server
def run_server(host: str = '0.0.0.0', port: int = 5000, debug: bool = True):
    """Run the landing page server."""
    app = create_app()
    logger.info(f"Starting server on {host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    run_server()

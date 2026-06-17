"""
Landing Page Module for MetaAdsAI
Mobile-first landing page system with fish catalog and WhatsApp ordering.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logging_system import get_logger

logger = get_logger('MetaAdsAI.landing')


@dataclass
class Product:
    """Product/Catalog item."""
    id: str
    name: str
    name_bn: str  # Bengali name
    category: str
    price: float
    price_unit: str
    image_url: str
    video_url: Optional[str] = None
    description: str = ""
    description_bn: str = ""
    in_stock: bool = True
    featured: bool = False
    tags: List[str] = field(default_factory=list)
    whatsapp_link: str = ""
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'name_bn': self.name_bn,
            'category': self.category,
            'price': self.price,
            'price_unit': self.price_unit,
            'image_url': self.image_url,
            'video_url': self.video_url,
            'description': self.description,
            'description_bn': self.description_bn,
            'in_stock': self.in_stock,
            'featured': self.featured,
            'tags': self.tags,
            'whatsapp_link': self.whatsapp_link,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Product':
        """Create from dictionary."""
        return cls(
            id=data.get('id', ''),
            name=data.get('name', ''),
            name_bn=data.get('name_bn', ''),
            category=data.get('category', ''),
            price=float(data.get('price', 0)),
            price_unit=data.get('price_unit', 'kg'),
            image_url=data.get('image_url', ''),
            video_url=data.get('video_url'),
            description=data.get('description', ''),
            description_bn=data.get('description_bn', ''),
            in_stock=data.get('in_stock', True),
            featured=data.get('featured', False),
            tags=data.get('tags', []),
            whatsapp_link=data.get('whatsapp_link', ''),
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', '')
        )


@dataclass
class Category:
    """Product category."""
    id: str
    name: str
    name_bn: str
    icon: str
    image_url: str
    product_count: int = 0


class ProductCatalog:
    """Product catalog manager."""

    def __init__(self, data_dir: str = "./data/catalog"):
        self.data_dir = Path(data_dir)
        self.products_file = self.data_dir / "products.json"
        self.categories_file = self.data_dir / "categories.json"
        self._products: Dict[str, Product] = {}
        self._categories: Dict[str, Category] = {}
        self._load()

    def _load(self):
        """Load products from file."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.products_file.exists():
            try:
                with open(self.products_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data.get('products', []):
                        product = Product.from_dict(item)
                        self._products[product.id] = product
                logger.info(f"Loaded {len(self._products)} products")
            except Exception as e:
                logger.error(f"Failed to load products: {e}")

        if self.categories_file.exists():
            try:
                with open(self.categories_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data.get('categories', []):
                        category = Category(
                            id=item['id'],
                            name=item['name'],
                            name_bn=item.get('name_bn', ''),
                            icon=item.get('icon', '🐟'),
                            image_url=item.get('image_url', ''),
                            product_count=item.get('product_count', 0)
                        )
                        self._categories[category.id] = category
            except Exception as e:
                logger.error(f"Failed to load categories: {e}")

        # Load default categories if empty
        if not self._categories:
            self._init_default_categories()

    def _init_default_categories(self):
        """Initialize default fish categories."""
        defaults = [
            Category("hilsha", "Hilsha/Ilish", "ইলিশ", "🐟", "", 0),
            Category("rohu", "Rohu Fish", "রুই মাছ", "🐠", "", 0),
            Category("catla", "Catla Fish", "কাতলা", "🐡", "", 0),
            Category("pangash", "Pangash", "পাঙাশ", "🦈", "", 0),
            Category("dry_fish", "Dry Fish", "শুটকি", "☀️", "", 0),
            Category("marine", "Marine Fish", "সামুদ্রিক মাছ", "🌊", "", 0),
            Category("freshwater", "Freshwater Fish", "মিঠা পানির মাছ", "💧", "", 0),
            Category("others", "Others", "অন্যান্য", "🐟", "", 0)
        ]

        for cat in defaults:
            self._categories[cat.id] = cat

        self._save_categories()

    def _save_products(self):
        """Save products to file."""
        with open(self.products_file, 'w', encoding='utf-8') as f:
            json.dump({
                'products': [p.to_dict() for p in self._products.values()],
                'updated_at': datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)

    def _save_categories(self):
        """Save categories to file."""
        categories = [
            {
                'id': c.id,
                'name': c.name,
                'name_bn': c.name_bn,
                'icon': c.icon,
                'image_url': c.image_url,
                'product_count': c.product_count
            }
            for c in self._categories.values()
        ]
        with open(self.categories_file, 'w', encoding='utf-8') as f:
            json.dump({'categories': categories}, f, ensure_ascii=False, indent=2)

    def get_all_products(self) -> List[Product]:
        """Get all products."""
        return list(self._products.values())

    def get_product(self, product_id: str) -> Optional[Product]:
        """Get product by ID."""
        return self._products.get(product_id)

    def get_products_by_category(self, category: str) -> List[Product]:
        """Get products by category."""
        return [p for p in self._products.values() if p.category == category]

    def get_featured_products(self) -> List[Product]:
        """Get featured products."""
        return [p for p in self._products.values() if p.featured and p.in_stock]

    def get_in_stock_products(self) -> List[Product]:
        """Get products in stock."""
        return [p for p in self._products.values() if p.in_stock]

    def get_all_categories(self) -> List[Category]:
        """Get all categories with product counts."""
        for cat in self._categories.values():
            cat.product_count = len([
                p for p in self._products.values()
                if p.category == cat.id
            ])
        return list(self._categories.values())

    def add_product(self, product: Product) -> bool:
        """Add a new product."""
        product.id = product.id or self._generate_id(product.name)
        product.created_at = product.created_at or datetime.now().isoformat()
        product.updated_at = datetime.now().isoformat()

        self._products[product.id] = product
        self._save_products()
        self._update_category_count(product.category)

        logger.info(f"Added product: {product.name}")
        return True

    def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update a product."""
        if product_id not in self._products:
            return False

        product = self._products[product_id]

        for key, value in updates.items():
            if hasattr(product, key):
                setattr(product, key, value)

        product.updated_at = datetime.now().isoformat()
        self._products[product_id] = product
        self._save_products()

        logger.info(f"Updated product: {product_id}")
        return True

    def delete_product(self, product_id: str) -> bool:
        """Delete a product."""
        if product_id in self._products:
            product = self._products.pop(product_id)
            self._save_products()
            self._update_category_count(product.category)
            logger.info(f"Deleted product: {product_id}")
            return True
        return False

    def _generate_id(self, name: str) -> str:
        """Generate unique ID from name."""
        base = name.lower().replace(' ', '-')[:20]
        import hashlib
        suffix = hashlib.md5(name.encode()).hexdigest()[:4]
        return f"{base}-{suffix}"

    def _update_category_count(self, category: str):
        """Update product count for category."""
        if category in self._categories:
            self._categories[category].product_count = len(
                self.get_products_by_category(category)
            )
            self._save_categories()


# Singleton
_catalog_instance: Optional[ProductCatalog] = None


def get_catalog() -> ProductCatalog:
    """Get product catalog singleton."""
    global _catalog_instance
    if _catalog_instance is None:
        _catalog_instance = ProductCatalog()
    return _catalog_instance

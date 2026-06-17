"""
WhatsApp Order Handler for Landing Page.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.utils.logging_system import get_logger

logger = get_logger('MetaAdsAI.landing')


@dataclass
class Order:
    """Customer order."""
    id: str
    customer_name: str
    customer_phone: str
    items: List[dict]
    total: float
    status: str  # pending, confirmed, preparing, delivered, cancelled
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'items': self.items,
            'total': self.total,
            'status': self.status,
            'notes': self.notes,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Order':
        return cls(
            id=data['id'],
            customer_name=data['customer_name'],
            customer_phone=data['customer_phone'],
            items=data['items'],
            total=float(data['total']),
            status=data['status'],
            notes=data.get('notes', ''),
            created_at=data.get('created_at', ''),
            updated_at=data.get('updated_at', '')
        )


class OrderManager:
    """Manages orders from WhatsApp."""

    WHATSAPP_BASE = "https://wa.me"

    def __init__(self, whatsapp_number: str = "", data_dir: str = "./data/orders"):
        self.whatsapp_number = whatsapp_number
        self.data_dir = Path(data_dir)
        self.orders_file = self.data_dir / "orders.json"
        self._orders: dict = {}
        self._load()

    def _load(self):
        """Load orders from file."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.orders_file.exists():
            try:
                with open(self.orders_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data.get('orders', []):
                        order = Order.from_dict(item)
                        self._orders[order.id] = order
                logger.info(f"Loaded {len(self._orders)} orders")
            except Exception as e:
                logger.error(f"Failed to load orders: {e}")

    def _save(self):
        """Save orders to file."""
        with open(self.orders_file, 'w', encoding='utf-8') as f:
            json.dump({
                'orders': [o.to_dict() for o in self._orders.values()]
            }, f, ensure_ascii=False, indent=2)

    def create_whatsapp_link(
        self,
        product_id: str,
        product_name: str,
        price: str
    ) -> str:
        """Create WhatsApp order link for a product."""
        message = f"🛒 Order Request\n\nProduct: {product_name}\nPrice: {price}\n\nI want to order this product."
        encoded_message = self._url_encode(message)

        if self.whatsapp_number:
            return f"{self.WHATSAPP_BASE}/{self.whatsapp_number}?text={encoded_message}"
        return f"{self.WHATSAPP_BASE}/?text={encoded_message}"

    def create_order_link(
        self,
        items: List[dict],
        total: float
    ) -> str:
        """Create WhatsApp link for cart order."""
        items_text = "\n".join([
            f"• {item['name']} x{item['quantity']} = {item['price']}"
            for item in items
        ])

        message = (
            f"🛒 New Order\n\n"
            f"{items_text}\n\n"
            f"Total: {total}\n\n"
            f"Please confirm my order."
        )

        encoded_message = self._url_encode(message)

        if self.whatsapp_number:
            return f"{self.WHATSAPP_BASE}/{self.whatsapp_number}?text={encoded_message}"
        return f"{self.WHATSAPP_BASE}/?text={encoded_message}"

    def _url_encode(self, text: str) -> str:
        """URL encode text."""
        import urllib.parse
        return urllib.parse.quote(text)

    def create_order(
        self,
        customer_name: str,
        customer_phone: str,
        items: List[dict],
        total: float,
        notes: str = ""
    ) -> Order:
        """Create a new order."""
        order_id = self._generate_order_id()

        order = Order(
            id=order_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            items=items,
            total=total,
            status='pending',
            notes=notes,
            created_at=datetime.now().isoformat()
        )

        self._orders[order_id] = order
        self._save()

        logger.info(f"Created order: {order_id}")
        return order

    def update_order_status(self, order_id: str, status: str) -> bool:
        """Update order status."""
        if order_id in self._orders:
            self._orders[order_id].status = status
            self._orders[order_id].updated_at = datetime.now().isoformat()
            self._save()
            return True
        return False

    def get_order(self, order_id: str) -> Optional[Order]:
        """Get order by ID."""
        return self._orders.get(order_id)

    def get_all_orders(self) -> List[Order]:
        """Get all orders."""
        return list(self._orders.values())

    def get_orders_by_status(self, status: str) -> List[Order]:
        """Get orders by status."""
        return [o for o in self._orders.values() if o.status == status]

    def _generate_order_id(self) -> str:
        """Generate unique order ID."""
        import uuid
        timestamp = datetime.now().strftime('%Y%m%d')
        short_uuid = uuid.uuid4().hex[:6].upper()
        return f"ORD-{timestamp}-{short_uuid}"

    def send_confirmation(self, order: Order) -> Optional[str]:
        """Send order confirmation via WhatsApp."""
        items_text = "\n".join([
            f"• {item['name']} x{item['quantity']}"
            for item in order.items
        ])

        message = (
            f"✅ Order Confirmed!\n\n"
            f"Order ID: {order.id}\n\n"
            f"{items_text}\n\n"
            f"Total: {order.total}\n\n"
            "We'll notify you when it's ready! 🚀"
        )

        return self.create_whatsapp_link(
            order.id,
            order.customer_name,
            str(order.total)
        )


# Singleton
_order_manager_instance: Optional[OrderManager] = None


def get_order_manager() -> OrderManager:
    """Get order manager singleton."""
    global _order_manager_instance
    if _order_manager_instance is None:
        _order_manager_instance = OrderManager()
    return _order_manager_instance

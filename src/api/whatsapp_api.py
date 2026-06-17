"""
WhatsApp Business API Connector for MetaAdsAI
Handles WhatsApp Business API interactions for customer messaging.
"""

import hashlib
import hmac
import time
import urllib.parse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from src.config import get_config
from src.utils.logging_system import get_api_logger

logger = get_api_logger()


@dataclass
class WhatsAppMessage:
    """WhatsApp message data."""
    message_id: str
    from_number: str
    to_number: str
    message_type: str
    content: str
    timestamp: str
    status: str


@dataclass
class WhatsAppTemplate:
    """WhatsApp message template."""
    name: str
    language: str
    components: List[Dict]
    category: str = "MARKETING"


@dataclass
class WhatsAppConversation:
    """WhatsApp conversation analytics."""
    conversation_id: str
    started_at: str
    ended_at: Optional[str]
    platform: str
    cost: float
    init_method: str


class WhatsAppBusinessAPI:
    """WhatsApp Business API connector."""

    def __init__(self, access_token: Optional[str] = None):
        config = get_config()
        self.access_token = access_token or config.whatsapp.access_token
        self.phone_number_id = config.whatsapp.phone_number_id
        self.business_account_id = config.whatsapp.business_account_id
        self.api_version = config.whatsapp.api_version
        self._base_url = f"https://graph.facebook.com/{self.api_version}"

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict:
        """Make an API request to WhatsApp Business API."""
        url = f"{self._base_url}/{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        try:
            time.sleep(0.2)  # Rate limiting

            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data
            )

            if response.status_code == 429:
                logger.warning("WhatsApp API rate limited")
                time.sleep(10)
                return self._make_request(method, endpoint, params, data)

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"WhatsApp API request failed: {e}")
            raise

    def get_phone_number(self) -> Dict:
        """Get phone number information."""
        return self._make_request(
            "GET",
            f"{self.phone_number_id}"
        )

    def get_business_info(self) -> Dict:
        """Get WhatsApp Business account information."""
        return self._make_request(
            "GET",
            f"{self.business_account_id}"
        )

    # ============ Message Operations ============

    def send_text_message(
        self,
        to: str,
        message: str
    ) -> Optional[str]:
        """Send a text message."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": message
            }
        }

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        if message_id:
            logger.info(f"Sent WhatsApp message: {message_id}")

        return message_id

    def send_image_message(
        self,
        to: str,
        image_url: str,
        caption: Optional[str] = None
    ) -> Optional[str]:
        """Send an image message."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "image",
            "image": {
                "link": image_url,
                "caption": caption or ""
            }
        }

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        if message_id:
            logger.info(f"Sent WhatsApp image: {message_id}")

        return message_id

    def send_video_message(
        self,
        to: str,
        video_url: str,
        caption: Optional[str] = None
    ) -> Optional[str]:
        """Send a video message."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "video",
            "video": {
                "link": video_url,
                "caption": caption or ""
            }
        }

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        if message_id:
            logger.info(f"Sent WhatsApp video: {message_id}")

        return message_id

    def send_document_message(
        self,
        to: str,
        document_url: str,
        filename: str,
        caption: Optional[str] = None
    ) -> Optional[str]:
        """Send a document message."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "document",
            "document": {
                "link": document_url,
                "filename": filename,
                "caption": caption or ""
            }
        }

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        return message_id

    def send_interactive_buttons(
        self,
        to: str,
        header_text: str,
        body_text: str,
        footer_text: str,
        buttons: List[Dict]
    ) -> Optional[str]:
        """Send an interactive button message."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "buttons",
                "header": {
                    "type": "text",
                    "text": header_text
                },
                "body": {
                    "text": body_text
                },
                "footer": {
                    "text": footer_text
                },
                "action": {
                    "buttons": buttons
                }
            }
        }

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        if message_id:
            logger.info(f"Sent WhatsApp interactive buttons: {message_id}")

        return message_id

    def send_order_button(
        self,
        to: str,
        product_name: str,
        price: str,
        product_id: str
    ) -> Optional[str]:
        """Send an order button message with quick reply."""
        buttons = [
            {
                "type": "reply",
                "reply": {
                    "id": f"order_{product_id}",
                    "title": "🛒 Order Now"
                }
            },
            {
                "type": "reply",
                "reply": {
                    "id": f"info_{product_id}",
                    "title": "ℹ️ More Info"
                }
            }
        ]

        return self.send_interactive_buttons(
            to=to,
            header_text=f"🛒 {product_name}",
            body_text=f"*Price:* {price}\n\nOrder now and get it delivered to your doorstep!",
            footer_text="Reply to place your order",
            buttons=buttons
        )

    # ============ Template Operations ============

    def send_template_message(
        self,
        to: str,
        template_name: str,
        language: str = "en",
        components: Optional[List[Dict]] = None
    ) -> Optional[str]:
        """Send a message using a template."""
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {
                    "code": language
                }
            }
        }

        if components:
            data["template"]["components"] = components

        response = self._make_request(
            "POST",
            f"{self.phone_number_id}/messages",
            data=data
        )

        message_id = response.get('messages', [{}])[0].get('id')
        if message_id:
            logger.info(f"Sent template message: {template_name}")

        return message_id

    def get_templates(self) -> List[Dict]:
        """Get message templates."""
        response = self._make_request(
            "GET",
            f"{self.business_account_id}/message_templates",
            params={"limit": 100}
        )

        templates = response.get('data', [])
        logger.info(f"Retrieved {len(templates)} templates")

        return templates

    def create_template(
        self,
        name: str,
        category: str,
        language: str,
        components: List[Dict]
    ) -> Optional[Dict]:
        """Create a new message template."""
        data = {
            "name": name,
            "category": category,
            "language": language,
            "components": components
        }

        response = self._make_request(
            "POST",
            f"{self.business_account_id}/message_templates",
            data=data
        )

        result = response.get('data', {})
        if result.get('id'):
            logger.info(f"Created template: {name}")

        return result

    # ============ Webhook Operations ============

    def verify_webhook(
        self,
        mode: str,
        token: str,
        challenge: str
    ) -> bool:
        """Verify webhook subscription."""
        if mode == "subscribe" and token == self.access_token:
            return True
        return False

    def process_webhook(self, payload: Dict) -> List[WhatsAppMessage]:
        """Process incoming webhook payload."""
        messages = []

        entry = payload.get('entry', [])
        for item in entry:
            changes = item.get('changes', [])
            for change in changes:
                value = change.get('value', {})
                statuses = value.get('statuses', [])

                for status in statuses:
                    messages.append(WhatsAppMessage(
                        message_id=status.get('id', ''),
                        from_number=value.get('metadata', {}).get('phone_number_id', ''),
                        to_number=status.get('recipient_id', ''),
                        message_type='status',
                        content=status.get('status', ''),
                        timestamp=status.get('timestamp', ''),
                        status=status.get('status', '')
                    ))

                messages_data = value.get('messages', [])
                for msg in messages_data:
                    messages.append(WhatsAppMessage(
                        message_id=msg.get('id', ''),
                        from_number=msg.get('from', ''),
                        to_number=value.get('metadata', {}).get('phone_number_id', ''),
                        message_type=msg.get('type', ''),
                        content=self._extract_message_content(msg),
                        timestamp=msg.get('timestamp', ''),
                        status='received'
                    ))

        logger.info(f"Processed {len(messages)} webhook messages")
        return messages

    def _extract_message_content(self, message: Dict) -> str:
        """Extract text content from message."""
        msg_type = message.get('type', '')
        if msg_type == 'text':
            return message.get('text', {}).get('body', '')
        elif msg_type == 'image':
            return '[Image]'
        elif msg_type == 'video':
            return '[Video]'
        elif msg_type == 'document':
            return '[Document]'
        elif msg_type == 'location':
            return f"[Location: {message.get('location', {}).get('name', '')}]"
        else:
            return f'[{msg_type}]'

    # ============ Analytics ============

    def get_conversations(
        self,
        start_date: str,
        end_date: str
    ) -> List[WhatsAppConversation]:
        """Get conversation analytics."""
        response = self._make_request(
            "GET",
            f"{self.business_account_id}/conversations",
            params={
                "start": start_date,
                "end": end_date
            }
        )

        conversations = []
        for item in response.get('data', []):
            conversations.append(WhatsAppConversation(
                conversation_id=item.get('id', ''),
                started_at=item.get('conversation_start', ''),
                ended_at=item.get('conversation_end'),
                platform=item.get('conversation_platform', ''),
                cost=float(item.get('conversation_cost', {}).get('amount', 0)),
                init_method=item.get('initiated_by', '')
            ))

        logger.info(f"Retrieved {len(conversations)} conversations")
        return conversations

    def get_message_logs(
        self,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """Get message logs for analytics."""
        response = self._make_request(
            "GET",
            f"{self.business_account_id}/message_logs",
            params={
                "start": start_date,
                "end": end_date
            }
        )

        return response

    def get_business_intelligence(
        self,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """Get business intelligence data."""
        response = self._make_request(
            "GET",
            f"{self.business_account_id}/business_intelligence",
            params={
                "start": start_date,
                "end": end_date
            }
        )

        return response

    # ============ Phone Number Operations ============

    def register_phone_number(self) -> bool:
        """Register a phone number."""
        data = {
            "messaging_product": "whatsapp",
            "pin": ""  # 2FA PIN if enabled
        }

        try:
            self._make_request(
                "POST",
                f"{self.phone_number_id}/register",
                data=data
            )
            logger.info("Phone number registered")
            return True
        except Exception as e:
            logger.error(f"Failed to register phone number: {e}")
            return False

    # ============ Broadcast Operations ============

    def send_bulk_message(
        self,
        recipients: List[str],
        message: str,
        delay_seconds: int = 2
    ) -> Dict[str, List[str]]:
        """Send message to multiple recipients."""
        successful = []
        failed = []

        for recipient in recipients:
            try:
                message_id = self.send_text_message(recipient, message)
                if message_id:
                    successful.append(recipient)
                else:
                    failed.append(recipient)
            except Exception as e:
                logger.error(f"Failed to send to {recipient}: {e}")
                failed.append(recipient)

            time.sleep(delay_seconds)

        logger.info(f"Bulk send: {len(successful)} successful, {len(failed)} failed")

        return {
            "successful": successful,
            "failed": failed
        }

    def send_campaign_to_customers(
        self,
        customer_segment: str,
        template_name: str,
        header_vars: Optional[List[str]] = None,
        body_vars: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Send a campaign to a customer segment."""
        components = []

        if header_vars:
            components.append({
                "type": "header",
                "parameters": [{"type": "text", "text": var} for var in header_vars]
            })

        if body_vars:
            components.append({
                "type": "body",
                "parameters": [{"type": "text", "text": var} for var in body_vars]
            })

        # This would integrate with a customer database
        # For now, return template info
        return {
            "template": template_name,
            "segment": customer_segment,
            "components": components,
            "status": "ready"
        }


class WhatsAppOrderManager:
    """Manage WhatsApp orders from conversations."""

    def __init__(self, api: WhatsAppBusinessAPI):
        self.api = api

    def send_order_confirmation(
        self,
        customer_number: str,
        order_id: str,
        items: List[Dict],
        total: str
    ) -> Optional[str]:
        """Send order confirmation to customer."""
        items_text = "\n".join([
            f"• {item['name']} x{item['quantity']} = {item['price']}"
            for item in items
        ])

        message = (
            f"🛒 *Order Confirmed!*\n\n"
            f"Order ID: {order_id}\n\n"
            f"{items_text}\n\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"*Total: {total}*\n\n"
            "We'll notify you when your order is ready! 🚀"
        )

        return self.api.send_text_message(customer_number, message)

    def send_delivery_notification(
        self,
        customer_number: str,
        order_id: str,
        eta: str,
        tracking_url: Optional[str] = None
    ) -> Optional[str]:
        """Send delivery notification."""
        message = (
            f"📦 *Order #{order_id} Update*\n\n"
            f"✅ Your order is on its way!\n"
            f"⏱️ Estimated arrival: {eta}\n"
        )

        if tracking_url:
            message += f"\nTrack: {tracking_url}"

        return self.api.send_text_message(customer_number, message)

    def send_payment_request(
        self,
        customer_number: str,
        amount: str,
        payment_link: Optional[str] = None
    ) -> Optional[str]:
        """Send payment request with bKash/Nagad."""
        buttons = [
            {
                "type": "reply",
                "reply": {
                    "id": "payment_done",
                    "title": "✅ Payment Done"
                }
            }
        ]

        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": customer_number,
            "type": "interactive",
            "interactive": {
                "type": "buttons",
                "body": {
                    "text": f"💰 *Payment Required*\n\nAmount: *{amount}*\n\nPlease complete payment to confirm your order."
                },
                "action": {
                    "buttons": buttons
                }
            }
        }

        if payment_link:
            data["interactive"]["footer"] = {
                "text": f"bKash/Nagad: {payment_link}"
            }

        try:
            response = self.api._make_request(
                "POST",
                f"{self.api.phone_number_id}/messages",
                data=data
            )
            return response.get('messages', [{}])[0].get('id')
        except Exception as e:
            logger.error(f"Failed to send payment request: {e}")
            return None


# Singleton instances
_whatsapp_api_instance: Optional[WhatsAppBusinessAPI] = None
_order_manager_instance: Optional[WhatsAppOrderManager] = None


def get_whatsapp_api() -> Optional[WhatsAppBusinessAPI]:
    """Get or create WhatsApp API singleton."""
    global _whatsapp_api_instance
    if _whatsapp_api_instance is None:
        config = get_config()
        if config.whatsapp.access_token:
            _whatsapp_api_instance = WhatsAppBusinessAPI()
    return _whatsapp_api_instance


def get_order_manager() -> Optional[WhatsAppOrderManager]:
    """Get or create order manager singleton."""
    global _order_manager_instance
    api = get_whatsapp_api()
    if api and _order_manager_instance is None:
        _order_manager_instance = WhatsAppOrderManager(api)
    return _order_manager_instance

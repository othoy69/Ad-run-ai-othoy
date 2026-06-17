"""
Meta Marketing API Connector for MetaAdsAI
Handles Facebook, Instagram, and Meta Ads API interactions.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import requests

from src.config import get_config

# Lazy logger initialization
_logger = None


def _get_logger():
    """Get or create the module logger."""
    global _logger
    if _logger is None:
        from src.utils.logging_system import get_api_logger
        _logger = get_api_logger()
    return _logger


def _log_info(msg: str):
    _get_logger().info(msg)


def _log_warning(msg: str):
    _get_logger().warning(msg)


def _log_error(msg: str):
    _get_logger().error(msg)


@dataclass
class AdMetrics:
    """Ad campaign metrics."""
    campaign_id: str
    campaign_name: str
    spend: float
    impressions: int
    clicks: int
    reach: int
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    date_start: str = ""
    date_end: str = ""


@dataclass
class Campaign:
    """Campaign data."""
    id: str
    name: str
    objective: str
    status: str
    daily_budget: Optional[float] = None
    lifetime_budget: Optional[float] = None
    insights: Optional[Dict] = None


@dataclass
class AdSet:
    """Ad set data."""
    id: str
    name: str
    campaign_id: str
    status: str
    daily_budget: Optional[float] = None
    bid_strategy: Optional[str] = None


@dataclass
class Ad:
    """Ad data."""
    id: str
    name: str
    adset_id: str
    status: str
    creative_title: Optional[str] = None
    creative_body: Optional[str] = None


@dataclass
class Insights:
    """Insights data."""
    campaign_id: str
    adset_id: Optional[str] = None
    ad_id: Optional[str] = None
    spend: float = 0.0
    impressions: int = 0
    clicks: int = 0
    reach: int = 0
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    date_start: str = ""
    date_end: str = ""


@dataclass
class PagePost:
    """Facebook/Instagram post data."""
    post_id: str
    message: str
    created_time: str
    permalink_url: str
    is_published: bool = True


class RateLimitError(Exception):
    """Raised when rate limit is exceeded."""
    pass


class AuthenticationError(Exception):
    """Raised when authentication fails."""
    pass


class APIRequestError(Exception):
    """Raised when API request fails."""
    pass


class MetaMarketingAPI:
    """Meta Marketing API connector with retry and rate limit handling."""

    BASE_URL = "https://graph.facebook.com"
    API_VERSION = "v19.0"

    def __init__(
        self,
        access_token: Optional[str] = None,
        ad_account_id: Optional[str] = None,
        retry_count: int = 3,
        rate_limit_delay: float = 0.5
    ):
        config = get_config()
        self.access_token = access_token or config.meta.access_token
        self.ad_account_id = ad_account_id or config.meta.ad_account_id
        self.page_id = config.meta.page_id
        self.page_access_token = config.meta.page_access_token
        self.instagram_account_id = config.meta.instagram_business_account_id
        self.instagram_access_token = config.meta.instagram_access_token
        self._retry_count = retry_count
        self._rate_limit_delay = rate_limit_delay
        self._session = requests.Session()

    def _get_logger(self):
        """Lazy logger getter."""
        global _logger
        if _logger is None:
            from src.utils.logging_system import get_api_logger
            _logger = get_api_logger()
        return _logger

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        access_token: Optional[str] = None,
        retry: int = 0
    ) -> Dict:
        """Make an API request with rate limiting and retries."""
        url = f"{self.BASE_URL}/{self.API_VERSION}/{endpoint}"
        token = access_token or self.access_token

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        request_params = {"access_token": token}
        if params:
            request_params.update(params)

        try:
            # Rate limiting delay
            time.sleep(self._rate_limit_delay)

            response = self._session.request(
                method=method,
                url=url,
                headers=headers,
                params=request_params,
                json=data
            )

            # Handle rate limiting (429)
            if response.status_code == 429:
                wait_time = int(response.headers.get('Retry-After', 60))
                self._get_logger().warning(f"Rate limited, waiting {wait_time}s")
                if retry < self._retry_count:
                    time.sleep(wait_time)
                    return self._make_request(
                        method, endpoint, params, data, access_token, retry + 1
                    )
                raise RateLimitError(f"Rate limit exceeded after {self._retry_count} retries")

            # Handle authentication errors
            if response.status_code == 401:
                raise AuthenticationError("Invalid or expired access token")

            # Handle other errors
            if response.status_code >= 400:
                error_data = response.json() if response.content else {}
                error_msg = error_data.get('error', {}).get('message', response.text)
                self._get_logger().error(f"API error {response.status_code}: {error_msg}")
                if retry < self._retry_count:
                    time.sleep(2 ** retry)
                    return self._make_request(
                        method, endpoint, params, data, access_token, retry + 1
                    )
                raise APIRequestError(f"Request failed: {error_msg}")

            return response.json()

        except requests.exceptions.RequestException as e:
            self._get_logger().warning(f"Request failed, retry {retry + 1}/{self._retry_count}: {e}")
            if retry < self._retry_count:
                time.sleep(2 ** retry)
                return self._make_request(
                    method, endpoint, params, data, access_token, retry + 1
                )
            self._get_logger().error(f"API request failed after {self._retry_count} retries: {e}")
            raise APIRequestError(f"Request failed after {self._retry_count} retries: {e}")

    # ============ Campaign Methods ============

    def get_campaigns(
        self,
        date_preset: str = "last_30d",
        fields: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[Campaign]:
        """Get ad campaigns from the ad account."""
        if fields is None:
            fields = ["id", "name", "objective", "status", "daily_budget", "lifetime_budget"]

        params = {
            "fields": ",".join(fields),
            "date_preset": date_preset,
            "limit": limit
        }

        response = self._make_request(
            "GET",
            f"act_{self.ad_account_id}/campaigns",
            params=params
        )

        campaigns = []
        for item in response.get('data', []):
            campaigns.append(Campaign(
                id=item.get('id', ''),
                name=item.get('name', ''),
                objective=item.get('objective', ''),
                status=item.get('status', ''),
                daily_budget=self._parse_budget(item.get('daily_budget')),
                lifetime_budget=self._parse_budget(item.get('lifetime_budget')),
                insights=item.get('insights', {}).get('data', [{}])[0] if 'insights' in item else None
            ))

        self._get_logger().info(f"Retrieved {len(campaigns)} campaigns")
        return campaigns

    def get_campaign(self, campaign_id: str) -> Optional[Campaign]:
        """Get a single campaign by ID."""
        params = {
            "fields": "id,name,objective,status,daily_budget,lifetime_budget,insights"
        }

        try:
            response = self._make_request("GET", campaign_id, params=params)
            item = response
            return Campaign(
                id=item.get('id', ''),
                name=item.get('name', ''),
                objective=item.get('objective', ''),
                status=item.get('status', ''),
                daily_budget=self._parse_budget(item.get('daily_budget')),
                lifetime_budget=self._parse_budget(item.get('lifetime_budget'))
            )
        except Exception as e:
            self._get_logger().error(f"Failed to get campaign {campaign_id}: {e}")
            return None

    def update_campaign(
        self,
        campaign_id: str,
        status: Optional[str] = None,
        daily_budget: Optional[float] = None,
        lifetime_budget: Optional[float] = None
    ) -> bool:
        """Update campaign settings."""
        data = {}
        if status:
            data['status'] = status
        if daily_budget is not None:
            data['daily_budget'] = str(int(daily_budget * 100))
        if lifetime_budget is not None:
            data['lifetime_budget'] = str(int(lifetime_budget * 100))

        if not data:
            return False

        try:
            self._make_request("POST", campaign_id, data=data)
            self._get_logger().info(f"Updated campaign {campaign_id}")
            return True
        except Exception as e:
            self._get_logger().error(f"Failed to update campaign {campaign_id}: {e}")
            return False

    # ============ AdSet Methods ============

    def get_adsets(
        self,
        campaign_id: Optional[str] = None,
        fields: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[AdSet]:
        """Get ad sets, optionally filtered by campaign."""
        if fields is None:
            fields = ["id", "name", "campaign_id", "status", "daily_budget", "bid_strategy"]

        params = {
            "fields": ",".join(fields),
            "limit": limit
        }

        endpoint = f"act_{self.ad_account_id}/adsets" if campaign_id is None else f"{campaign_id}/adsets"

        response = self._make_request("GET", endpoint, params=params)

        adsets = []
        for item in response.get('data', []):
            adsets.append(AdSet(
                id=item.get('id', ''),
                name=item.get('name', ''),
                campaign_id=item.get('campaign_id', ''),
                status=item.get('status', ''),
                daily_budget=self._parse_budget(item.get('daily_budget')),
                bid_strategy=item.get('bid_strategy')
            ))

        self._get_logger().info(f"Retrieved {len(adsets)} ad sets")
        return adsets

    def get_adset(self, adset_id: str) -> Optional[AdSet]:
        """Get a single ad set by ID."""
        params = {
            "fields": "id,name,campaign_id,status,daily_budget,bid_strategy"
        }

        try:
            response = self._make_request("GET", adset_id, params=params)
            item = response
            return AdSet(
                id=item.get('id', ''),
                name=item.get('name', ''),
                campaign_id=item.get('campaign_id', ''),
                status=item.get('status', ''),
                daily_budget=self._parse_budget(item.get('daily_budget')),
                bid_strategy=item.get('bid_strategy')
            )
        except Exception as e:
            self._get_logger().error(f"Failed to get adset {adset_id}: {e}")
            return None

    def update_adset(
        self,
        adset_id: str,
        status: Optional[str] = None,
        daily_budget: Optional[float] = None
    ) -> bool:
        """Update ad set settings."""
        data = {}
        if status:
            data['status'] = status
        if daily_budget is not None:
            data['daily_budget'] = str(int(daily_budget * 100))

        if not data:
            return False

        try:
            self._make_request("POST", adset_id, data=data)
            self._get_logger().info(f"Updated adset {adset_id}")
            return True
        except Exception as e:
            self._get_logger().error(f"Failed to update adset {adset_id}: {e}")
            return False

    # ============ Ad Methods ============

    def get_ads(
        self,
        adset_id: Optional[str] = None,
        fields: Optional[List[str]] = None,
        limit: int = 100
    ) -> List[Ad]:
        """Get ads, optionally filtered by adset."""
        if fields is None:
            fields = ["id", "name", "adset_id", "status", "creative{title,body,image_url}"]

        params = {
            "fields": ",".join(fields),
            "limit": limit
        }

        endpoint = f"act_{self.ad_account_id}/ads" if adset_id is None else f"{adset_id}/ads"

        response = self._make_request("GET", endpoint, params=params)

        ads = []
        for item in response.get('data', []):
            creative = item.get('creative', {})
            ads.append(Ad(
                id=item.get('id', ''),
                name=item.get('name', ''),
                adset_id=item.get('adset_id', ''),
                status=item.get('status', ''),
                creative_title=creative.get('title'),
                creative_body=creative.get('body')
            ))

        self._get_logger().info(f"Retrieved {len(ads)} ads")
        return ads

    def get_ad(self, ad_id: str) -> Optional[Ad]:
        """Get a single ad by ID."""
        params = {
            "fields": "id,name,adset_id,status,creative{title,body,image_url}"
        }

        try:
            response = self._make_request("GET", ad_id, params=params)
            item = response
            creative = item.get('creative', {})
            return Ad(
                id=item.get('id', ''),
                name=item.get('name', ''),
                adset_id=item.get('adset_id', ''),
                status=item.get('status', ''),
                creative_title=creative.get('title'),
                creative_body=creative.get('body')
            )
        except Exception as e:
            self._get_logger().error(f"Failed to get ad {ad_id}: {e}")
            return None

    def update_ad(self, ad_id: str, status: Optional[str] = None) -> bool:
        """Update ad status."""
        if not status:
            return False

        try:
            self._make_request("POST", ad_id, data={'status': status})
            self._get_logger().info(f"Updated ad {ad_id}")
            return True
        except Exception as e:
            self._get_logger().error(f"Failed to update ad {ad_id}: {e}")
            return False

    # ============ Insights Methods ============

    def get_insights(
        self,
        level: str = "campaign",
        date_preset: Optional[str] = None,
        date_range: Optional[Dict] = None,
        fields: Optional[List[str]] = None
    ) -> List[Insights]:
        """Get insights at campaign, adset, or ad level."""
        if fields is None:
            fields = [
                "campaign_id", "adset_id", "ad_id",
                "spend", "impressions", "clicks", "reach", "ctr", "cpc", "cpm"
            ]

        params = {
            "fields": ",".join(fields),
            "level": level,
            "limit": 100
        }

        if date_preset:
            params["date_preset"] = date_preset
        elif date_range:
            params["time_range"] = f"{date_range['since']},{date_range['until']}"

        response = self._make_request(
            "GET",
            f"act_{self.ad_account_id}/insights",
            params=params
        )

        insights = []
        for item in response.get('data', []):
            spend = float(item.get('spend', 0))
            impressions = int(item.get('impressions', 0))
            clicks = int(item.get('clicks', 0))
            reach = int(item.get('reach', 0))

            insights.append(Insights(
                campaign_id=item.get('campaign_id', ''),
                adset_id=item.get('adset_id'),
                ad_id=item.get('ad_id'),
                spend=spend,
                impressions=impressions,
                clicks=clicks,
                reach=reach,
                ctr=float(item.get('ctr', 0)),
                cpc=float(item.get('cpc', 0)),
                cpm=float(item.get('cpm', 0)),
                date_start=item.get('date_start', ''),
                date_end=item.get('date_end', '')
            ))

        self._get_logger().info(f"Retrieved {len(insights)} insights records")
        return insights

    def get_campaign_insights(
        self,
        campaign_id: str,
        date_range: Optional[Dict] = None
    ) -> List[Insights]:
        """Get insights for a specific campaign."""
        params = {
            "fields": "spend,impressions,clicks,reach,ctr,cpc,cpm",
            "level": "campaign",
            "limit": 100
        }

        if date_range:
            params["time_range"] = f"{date_range['since']},{date_range['until']}"

        response = self._make_request("GET", f"{campaign_id}/insights", params=params)

        insights = []
        for item in response.get('data', []):
            insights.append(Insights(
                campaign_id=campaign_id,
                spend=float(item.get('spend', 0)),
                impressions=int(item.get('impressions', 0)),
                clicks=int(item.get('clicks', 0)),
                reach=int(item.get('reach', 0)),
                ctr=float(item.get('ctr', 0)),
                cpc=float(item.get('cpc', 0)),
                cpm=float(item.get('cpm', 0)),
                date_start=item.get('date_start', ''),
                date_end=item.get('date_end', '')
            ))

        return insights

    # ============ Helper Methods ============

    @staticmethod
    def _parse_budget(value: Optional[str]) -> Optional[float]:
        """Parse budget from cents to dollars."""
        if value is None:
            return None
        try:
            return float(value) / 100
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _calculate_ctr(clicks: int, impressions: int) -> float:
        """Calculate click-through rate."""
        return (clicks / impressions * 100) if impressions > 0 else 0.0

    @staticmethod
    def _calculate_cpc(spend: float, clicks: int) -> float:
        """Calculate cost per click."""
        return (spend / clicks) if clicks > 0 else 0.0

    @staticmethod
    def _calculate_cpm(spend: float, impressions: int) -> float:
        """Calculate cost per thousand impressions."""
        return (spend / impressions * 1000) if impressions > 0 else 0.0

    # ============ Token Management ============

    def validate_access_token(self) -> bool:
        """Validate if the access token is valid."""
        try:
            response = self._make_request(
                "GET",
                "me",
                params={"fields": "id,name"}
            )
            return 'id' in response
        except Exception:
            return False

    def refresh_access_token(self, app_id: str, app_secret: str) -> Optional[str]:
        """Refresh the access token."""
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": self.access_token
        }

        try:
            response = requests.get(
                f"{self.BASE_URL}/oauth/access_token",
                params=params
            )
            data = response.json()
            new_token = data.get('access_token')
            if new_token:
                self.access_token = new_token
                self._get_logger().info("Access token refreshed successfully")
            return new_token
        except Exception as e:
            self._get_logger().error(f"Failed to refresh token: {e}")
            return None


# Singleton instance
_meta_api_instance: Optional[MetaMarketingAPI] = None


def get_meta_api() -> MetaMarketingAPI:
    """Get or create Meta API singleton."""
    global _meta_api_instance
    if _meta_api_instance is None:
        _meta_api_instance = MetaMarketingAPI()
    return _meta_api_instance


def reset_meta_api():
    """Reset the singleton instance (for testing)."""
    global _meta_api_instance
    _meta_api_instance = None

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
from src.utils.logging_system import get_api_logger

logger = get_api_logger()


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
class PagePost:
    """Facebook/Instagram post data."""
    post_id: str
    message: str
    created_time: str
    permalink_url: str
    is_published: bool = True


class MetaMarketingAPI:
    """Meta Marketing API connector."""

    BASE_URL = "https://graph.facebook.com"
    API_VERSION = "v19.0"

    def __init__(self, access_token: Optional[str] = None):
        config = get_config()
        self.access_token = access_token or config.meta.access_token
        self.ad_account_id = config.meta.ad_account_id
        self.page_id = config.meta.page_id
        self.page_access_token = config.meta.page_access_token
        self.instagram_account_id = config.meta.instagram_business_account_id
        self.instagram_access_token = config.meta.instagram_access_token
        self._rate_limit_delay = 0.5
        self._retry_count = 3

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

        default_params = {"access_token": token}
        if params:
            default_params.update(params)

        try:
            time.sleep(self._rate_limit_delay)

            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=default_params,
                json=data
            )

            if response.status_code == 429:
                if retry < self._retry_count:
                    wait_time = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"Rate limited, waiting {wait_time}s")
                    time.sleep(wait_time)
                    return self._make_request(method, endpoint, params, data, access_token, retry + 1)
                raise Exception("Rate limit exceeded")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            if retry < self._retry_count:
                logger.warning(f"Request failed, retry {retry + 1}/{self._retry_count}: {e}")
                time.sleep(2 ** retry)
                return self._make_request(method, endpoint, params, data, access_token, retry + 1)
            logger.error(f"API request failed after {self._retry_count} retries: {e}")
            raise

    # ============ Ad Campaign Methods ============

    def get_campaigns(
        self,
        date_preset: str = "last_30d",
        fields: Optional[List[str]] = None
    ) -> List[Dict]:
        """Get ad campaigns from the ad account."""
        if fields is None:
            fields = [
                "id", "name", "objective", "status",
                "insights{impressions,reach,clicks,spend,ctr,cpc,cpm}"
            ]

        params = {
            "fields": ",".join(fields),
            "date_preset": date_preset,
            "limit": 100
        }

        response = self._make_request(
            "GET",
            f"act_{self.ad_account_id}/campaigns",
            params=params
        )

        campaigns = response.get('data', [])
        logger.info(f"Retrieved {len(campaigns)} campaigns")

        return campaigns

    def get_ad_sets(self, campaign_id: str) -> List[Dict]:
        """Get ad sets for a campaign."""
        params = {
            "fields": "id,name,status,daily_budget,lifetime_budget,bid_strategy",
            "limit": 100
        }

        response = self._make_request(
            "GET",
            f"{campaign_id}/adsets",
            params=params
        )

        return response.get('data', [])

    def get_ads(self, ad_set_id: str) -> List[Dict]:
        """Get ads for an ad set."""
        params = {
            "fields": "id,name,status,creative{title,body,image_url}",
            "limit": 100
        }

        response = self._make_request(
            "GET",
            f"{ad_set_id}/ads",
            params=params
        )

        return response.get('data', [])

    def get_campaign_metrics(
        self,
        date_range: Optional[Dict] = None,
        level: str = "campaign"
    ) -> List[AdMetrics]:
        """Get detailed metrics for campaigns."""
        if date_range is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            date_range = {"since": start_date, "until": end_date}

        params = {
            "fields": ",".join([
                "campaign_id",
                "campaign_name",
                "spend",
                "impressions",
                "reach",
                "clicks",
                "ctr",
                "cpc",
                "cpm",
                "actions"
            ]),
            "time_range": f"{date_range['since']},{date_range['until']}",
            "level": level,
            "limit": 100
        }

        response = self._make_request(
            "GET",
            f"act_{self.ad_account_id}/insights",
            params=params
        )

        metrics = []
        for item in response.get('data', []):
            spend = float(item.get('spend', 0))
            impressions = int(item.get('impressions', 0))
            clicks = int(item.get('clicks', 0))
            reach = int(item.get('reach', 0))

            ctr = (clicks / impressions * 100) if impressions > 0 else 0
            cpc = (spend / clicks) if clicks > 0 else 0
            cpm = (spend / impressions * 1000) if impressions > 0 else 0

            metrics.append(AdMetrics(
                campaign_id=item.get('campaign_id', ''),
                campaign_name=item.get('campaign_name', ''),
                spend=spend,
                impressions=impressions,
                clicks=clicks,
                reach=reach,
                ctr=ctr,
                cpc=cpc,
                cpm=cpm,
                date_start=date_range['since'],
                date_end=date_range['until']
            ))

        logger.info(f"Retrieved {len(metrics)} campaign metrics")
        return metrics

    def update_campaign_budget(
        self,
        campaign_id: str,
        daily_budget: Optional[float] = None,
        lifetime_budget: Optional[float] = None
    ) -> bool:
        """Update campaign budget."""
        data = {}
        if daily_budget:
            data['daily_budget'] = str(int(daily_budget * 100))  # Convert to cents
        if lifetime_budget:
            data['lifetime_budget'] = str(int(lifetime_budget * 100))

        if not data:
            return False

        try:
            self._make_request(
                "POST",
                f"{campaign_id}",
                data=data
            )
            logger.info(f"Updated budget for campaign {campaign_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update campaign budget: {e}")
            return False

    # ============ Facebook Page Methods ============

    def get_page_info(self) -> Dict:
        """Get Facebook Page information."""
        params = {
            "fields": "id,name,about,fan_count,followers_count,picture"
        }

        return self._make_request(
            "GET",
            f"{self.page_id}",
            params=params,
            access_token=self.page_access_token
        )

    def create_page_post(
        self,
        message: str,
        image_path: Optional[str] = None,
        video_path: Optional[str] = None,
        link: Optional[str] = None
    ) -> Optional[PagePost]:
        """Create a post on the Facebook Page."""
        data = {"message": message}

        if link:
            data["link"] = link

        endpoint = f"{self.page_id}/feed"

        if image_path:
            # Photo post
            endpoint = f"{self.page_id}/photos"
            files = {'source': open(image_path, 'rb')}
            response = self._make_request(
                "POST",
                endpoint,
                data={"message": message, "access_token": self.page_access_token}
            )
            # Handle multipart separately
            try:
                response = requests.post(
                    f"{self.BASE_URL}/{self.API_VERSION}/{endpoint}",
                    params={"access_token": self.page_access_token},
                    files=files,
                    data={"message": message}
                )
                return PagePost(
                    post_id=response.json().get('post_id', ''),
                    message=message,
                    created_time=datetime.now().isoformat(),
                    permalink_url=response.json().get('permalink_url', ''),
                    is_published=True
                )
            except Exception as e:
                logger.error(f"Failed to upload image: {e}")
                return None

        response = self._make_request(
            "POST",
            endpoint,
            data=data,
            access_token=self.page_access_token
        )

        post_id = response.get('id', '')
        logger.info(f"Created Facebook post: {post_id}")

        return PagePost(
            post_id=post_id,
            message=message,
            created_time=datetime.now().isoformat(),
            permalink_url=f"https://facebook.com/{self.page_id}/posts/{post_id}",
            is_published=True
        )

    def get_page_posts(
        self,
        limit: int = 25,
        since: Optional[str] = None
    ) -> List[PagePost]:
        """Get recent posts from the Facebook Page."""
        params = {
            "fields": "id,message,created_time,full_picture,permalink_url,is_published",
            "limit": limit
        }

        if since:
            params["since"] = since

        response = self._make_request(
            "GET",
            f"{self.page_id}/posts",
            params=params,
            access_token=self.page_access_token
        )

        posts = []
        for item in response.get('data', []):
            posts.append(PagePost(
                post_id=item.get('id', ''),
                message=item.get('message', ''),
                created_time=item.get('created_time', ''),
                permalink_url=item.get('permalink_url', ''),
                is_published=item.get('is_published', True)
            ))

        return posts

    # ============ Instagram Methods ============

    def create_instagram_media(
        self,
        image_url: str,
        caption: str,
        is_carousel: bool = False
    ) -> Optional[str]:
        """Create Instagram media container."""
        container_type = "carousel" if is_carousel else "IMAGE"

        data = {
            "image_url": image_url,
            "caption": caption,
            "media_type": container_type
        }

        response = self._make_request(
            "POST",
            f"{self.instagram_account_id}/media",
            params=data,
            access_token=self.instagram_access_token
        )

        media_id = response.get('id')
        logger.info(f"Created Instagram media container: {media_id}")
        return media_id

    def publish_instagram_media(self, media_id: str) -> bool:
        """Publish Instagram media."""
        data = {"creation_id": media_id}

        try:
            self._make_request(
                "POST",
                f"{self.instagram_account_id}/media_publish",
                data=data,
                access_token=self.instagram_access_token
            )
            logger.info(f"Published Instagram media: {media_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to publish Instagram media: {e}")
            return False

    def get_instagram_media(
        self,
        limit: int = 25
    ) -> List[Dict]:
        """Get Instagram media."""
        params = {
            "fields": "id,caption,media_type,media_url,thumbnail_url,timestamp,permalink,like_count,comments_count",
            "limit": limit
        }

        response = self._make_request(
            "GET",
            f"{self.instagram_account_id}/media",
            params=params,
            access_token=self.instagram_access_token
        )

        return response.get('data', [])

    def create_instagram_story(
        self,
        image_url: str
    ) -> Optional[str]:
        """Create Instagram story."""
        data = {
            "image_url": image_url,
            "media_type": "STORIES"
        }

        response = self._make_request(
            "POST",
            f"{self.instagram_account_id}/media",
            params=data,
            access_token=self.instagram_access_token
        )

        media_id = response.get('id')
        if media_id:
            return self.publish_instagram_media(media_id)

        return None

    # ============ Utility Methods ============

    def refresh_access_token(self, app_id: str, app_secret: str) -> Optional[str]:
        """Refresh the page access token."""
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": self.page_access_token
        }

        response = requests.get(
            f"{self.BASE_URL}/oauth/access_token",
            params=params
        )

        data = response.json()
        new_token = data.get('access_token')

        if new_token:
            self.page_access_token = new_token
            logger.info("Access token refreshed successfully")

        return new_token

    def get_ad_account_insights(
        self,
        date_preset: str = "last_7d"
    ) -> Dict:
        """Get overall ad account insights."""
        params = {
            "date_preset": date_preset,
            "fields": "impressions,reach,clicks,spend,ctr,cpc,cpm,actions"
        }

        return self._make_request(
            "GET",
            f"act_{self.ad_account_id}/insights",
            params=params
        )


# Singleton instance
_meta_api_instance: Optional[MetaMarketingAPI] = None


def get_meta_api() -> MetaMarketingAPI:
    """Get or create Meta API singleton."""
    global _meta_api_instance
    if _meta_api_instance is None:
        _meta_api_instance = MetaMarketingAPI()
    return _meta_api_instance

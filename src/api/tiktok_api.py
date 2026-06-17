"""
TikTok Marketing API Connector for MetaAdsAI
Handles TikTok Ads API interactions.
"""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import requests

from src.config import get_config
from src.utils.logging_system import get_api_logger

logger = get_api_logger()


@dataclass
class TikTokAdMetrics:
    """TikTok ad metrics."""
    campaign_id: str
    campaign_name: str
    adgroup_id: str
    ad_id: str
    spend: float
    impressions: int
    clicks: int
    reach: int
    video_views: int
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    cpv: float = 0.0  # Cost per video view
    date: str = ""


@dataclass
class TikTokCampaign:
    """TikTok campaign data."""
    campaign_id: str
    campaign_name: str
    objective: str
    status: str
    budget: float
    budget_mode: str


class TikTokMarketingAPI:
    """TikTok Marketing API connector."""

    BASE_URL = "https://open.tiktokapis.com/v2"
    TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"

    def __init__(self, access_token: Optional[str] = None):
        config = get_config()
        self.access_token = access_token or config.tiktok.access_token
        self.app_id = config.tiktok.app_id
        self.app_secret = config.tiktok.app_secret
        self.advertiser_id = config.tiktok.advertiser_id
        self._rate_limit_delay = 0.3

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        body: Optional[Dict] = None
    ) -> Dict:
        """Make an API request to TikTok Marketing API."""
        url = f"{self.BASE_URL}/{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        try:
            time.sleep(self._rate_limit_delay)

            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=body
            )

            data = response.json()

            if data.get('error', {}).get('code') == '40102':
                logger.error("TikTok access token expired")
                raise Exception("TikTok access token expired")

            if data.get('error', {}).get('code') == '429':
                logger.warning("TikTok API rate limited")
                time.sleep(5)
                return self._make_request(method, endpoint, params, body)

            if response.status_code >= 400:
                logger.error(f"TikTok API error: {data}")
                raise Exception(f"API error: {data}")

            return data.get('data', data)

        except requests.exceptions.RequestException as e:
            logger.error(f"TikTok API request failed: {e}")
            raise

    def get_access_token(self, auth_code: str) -> Dict:
        """Exchange authorization code for access token."""
        data = {
            "client_key": self.app_id,
            "client_secret": self.app_secret,
            "code": auth_code,
            "grant_type": "authorization_code"
        }

        response = requests.post(self.TOKEN_URL, json=data)
        return response.json()

    def refresh_access_token(self) -> Optional[str]:
        """Refresh the access token."""
        data = {
            "client_key": self.app_id,
            "client_secret": self.app_secret,
            "grant_type": "refresh_token"
        }

        try:
            response = requests.post(self.TOKEN_URL, json=data)
            result = response.json()
            new_token = result.get('access_token')

            if new_token:
                self.access_token = new_token
                logger.info("TikTok access token refreshed")

            return new_token

        except Exception as e:
            logger.error(f"Failed to refresh TikTok token: {e}")
            return None

    # ============ Advertiser Operations ============

    def get_advertiser_info(self) -> Dict:
        """Get advertiser information."""
        return self._make_request(
            "GET",
            "advertiser/info",
            params={"advertiser_ids": [self.advertiser_id]}
        )

    def get_advertisers(self) -> List[Dict]:
        """Get list of authorized advertisers."""
        response = self._make_request("GET", "advertiser/list")
        return response.get('advertiser_list', [])

    # ============ Campaign Operations ============

    def get_campaigns(
        self,
        status_filter: Optional[str] = None,
        fields: Optional[List[str]] = None
    ) -> List[TikTokCampaign]:
        """Get campaigns for the advertiser."""
        if fields is None:
            fields = [
                "campaign_id", "campaign_name", "objective_type",
                "status", "budget", "budget_mode"
            ]

        body = {
            "advertiser_id": self.advertiser_id,
            "fields": fields,
            "page_size": 100
        }

        if status_filter:
            body["filtering"] = {"status": status_filter}

        response = self._make_request(
            "POST",
            "campaign/list",
            body=body
        )

        campaigns = []
        for item in response.get('list', []):
            campaigns.append(TikTokCampaign(
                campaign_id=item.get('campaign_id', ''),
                campaign_name=item.get('campaign_name', ''),
                objective=item.get('objective_type', ''),
                status=item.get('status', ''),
                budget=float(item.get('budget', 0)),
                budget_mode=item.get('budget_mode', '')
            ))

        logger.info(f"Retrieved {len(campaigns)} TikTok campaigns")
        return campaigns

    def create_campaign(
        self,
        campaign_name: str,
        objective_type: str,
        budget: float,
        budget_mode: str = "BUDGET_MODE_DAY"
    ) -> Optional[str]:
        """Create a new campaign."""
        body = {
            "advertiser_id": self.advertiser_id,
            "campaign_name": campaign_name,
            "objective_type": objective_type,
            "budget_mode": budget_mode,
            "budget": str(budget)
        }

        response = self._make_request("POST", "campaign/create", body=body)

        campaign_id = response.get('campaign_id')
        if campaign_id:
            logger.info(f"Created TikTok campaign: {campaign_id}")

        return campaign_id

    def update_campaign(
        self,
        campaign_id: str,
        updates: Dict
    ) -> bool:
        """Update a campaign."""
        body = {
            "advertiser_id": self.advertiser_id,
            "campaign_id": campaign_id,
            **updates
        }

        try:
            self._make_request("POST", "campaign/update", body=body)
            logger.info(f"Updated TikTok campaign: {campaign_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update campaign: {e}")
            return False

    # ============ Ad Group Operations ============

    def get_ad_groups(
        self,
        campaign_id: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> List[Dict]:
        """Get ad groups."""
        body = {
            "advertiser_id": self.advertiser_id,
            "fields": [
                "adgroup_id", "campaign_id", "adgroup_name",
                "status", "budget", "bid_type", "bid_amount"
            ],
            "page_size": 100
        }

        filters = {}
        if campaign_id:
            filters["campaign_ids"] = [campaign_id]
        if status_filter:
            filters["status"] = status_filter

        if filters:
            body["filtering"] = filters

        response = self._make_request("POST", "adgroup/list", body=body)

        return response.get('list', [])

    def create_ad_group(
        self,
        campaign_id: str,
        adgroup_name: str,
        placement_type: str,
        budget: float,
        bid_amount: float,
        scheduling_type: str = "SCHEDULING_TYPE_SCHEDULE"
    ) -> Optional[str]:
        """Create an ad group."""
        body = {
            "advertiser_id": self.advertiser_id,
            "campaign_id": campaign_id,
            "adgroup_name": adgroup_name,
            "placement_type": placement_type,
            "budget_mode": "BUDGET_MODE_DAY",
            "budget": str(budget),
            "bid_type": "BID_TYPE_CPC",
            "bid_amount": str(int(bid_amount * 100)),  # Convert to cents
            "scheduling_type": scheduling_type
        }

        response = self._make_request("POST", "adgroup/create", body=body)

        adgroup_id = response.get('adgroup_id')
        if adgroup_id:
            logger.info(f"Created TikTok ad group: {adgroup_id}")

        return adgroup_id

    # ============ Ad Creative Operations ============

    def get_ad_creatives(
        self,
        adgroup_id: Optional[str] = None
    ) -> List[Dict]:
        """Get ad creatives."""
        body = {
            "advertiser_id": self.advertiser_id,
            "fields": [
                "ad_id", "ad_name", "adgroup_id",
                "status", "creative_material_mode", "video_id"
            ],
            "page_size": 100
        }

        if adgroup_id:
            body["filtering"] = {"adgroup_ids": [adgroup_id]}

        response = self._make_request("POST", "ad/list", body=body)

        return response.get('list', [])

    def create_video_ad(
        self,
        adgroup_id: str,
        ad_name: str,
        video_url: str,
        title: str,
        description: str,
        call_to_action: str = "LEARN_MORE"
    ) -> Optional[str]:
        """Create a video ad."""
        body = {
            "advertiser_id": self.advertiser_id,
            "adgroup_id": adgroup_id,
            "ad_name": ad_name,
            "creative_material_mode": "UNIVERSAL_VIDEO",
            "video_id": video_url,  # In production, this should be an uploaded video ID
            "ad_title": title,
            "ad_description": description,
            "call_to_action": call_to_action
        }

        response = self._make_request("POST", "ad/create", body=body)

        ad_id = response.get('ad_id')
        if ad_id:
            logger.info(f"Created TikTok video ad: {ad_id}")

        return ad_id

    # ============ Analytics Methods ============

    def get_campaign_reports(
        self,
        campaign_ids: Optional[List[str]] = None,
        date_range: Optional[Dict] = None,
        metrics: Optional[List[str]] = None
    ) -> List[TikTokAdMetrics]:
        """Get campaign performance reports."""
        if date_range is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            date_range = {"start_date": start_date, "end_date": end_date}

        if metrics is None:
            metrics = [
                "spend", "impressions", "clicks", "reach",
                "video_views", "ctr", "cpc", "cpm", "cpv"
            ]

        body = {
            "advertiser_id": self.advertiser_id,
            "fields": [
                "campaign_id", "campaign_name", "adgroup_id", "ad_id",
                *metrics
            ],
            "page_size": 1000,
            "report_range": f"{date_range['start_date']}_{date_range['end_date']}"
        }

        if campaign_ids:
            body["filtering"] = {"campaign_ids": campaign_ids}

        response = self._make_request("POST", "report/integrated/get", body=body)

        reports = []
        for item in response.get('data', []):
            spend = float(item.get('spend', 0))
            impressions = int(item.get('impressions', 0))
            clicks = int(item.get('clicks', 0))
            reach = int(item.get('reach', 0))
            video_views = int(item.get('video_views', 0))

            reports.append(TikTokAdMetrics(
                campaign_id=item.get('campaign_id', ''),
                campaign_name=item.get('campaign_name', ''),
                adgroup_id=item.get('adgroup_id', ''),
                ad_id=item.get('ad_id', ''),
                spend=spend,
                impressions=impressions,
                clicks=clicks,
                reach=reach,
                video_views=video_views,
                ctr=(clicks / impressions * 100) if impressions > 0 else 0,
                cpc=(spend / clicks) if clicks > 0 else 0,
                cpm=(spend / impressions * 1000) if impressions > 0 else 0,
                cpv=(spend / video_views) if video_views > 0 else 0,
                date=date_range['end_date']
            ))

        logger.info(f"Retrieved {len(reports)} TikTok report records")
        return reports

    def get_adgroup_reports(
        self,
        adgroup_ids: List[str],
        date_range: Optional[Dict] = None
    ) -> List[Dict]:
        """Get ad group performance reports."""
        if date_range is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            date_range = {"start_date": start_date, "end_date": end_date}

        body = {
            "advertiser_id": self.advertiser_id,
            "fields": [
                "adgroup_id", "adgroup_name", "campaign_id",
                "spend", "impressions", "clicks", "reach", "ctr"
            ],
            "filtering": {"adgroup_ids": adgroup_ids},
            "page_size": 100,
            "report_range": f"{date_range['start_date']}_{date_range['end_date']}"
        }

        response = self._make_request("POST", "report/integrated/get", body=body)

        return response.get('data', [])

    # ============ Video Operations ============

    def upload_video(
        self,
        file_path: str,
        title: str
    ) -> Optional[str]:
        """Upload a video to TikTok."""
        from pathlib import Path

        file_size = Path(file_path).stat().st_size
        upload_url = f"{self.BASE_URL}/video/upload"

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/octet-stream"
        }

        params = {
            "advertiser_id": self.advertiser_id
        }

        data = {
            "video_description": title
        }

        with open(file_path, 'rb') as f:
            response = requests.post(
                upload_url,
                headers=headers,
                params=params,
                data=f
            )

        result = response.json()
        video_id = result.get('video_id')

        if video_id:
            logger.info(f"Uploaded video to TikTok: {video_id}")

        return video_id

    def get_video_info(self, video_id: str) -> Dict:
        """Get video information."""
        body = {
            "advertiser_id": self.advertiser_id,
            "video_ids": [video_id]
        }

        return self._make_request("POST", "video/info", body=body)

    # ============ Audience Methods ============

    def get_audiences(self) -> List[Dict]:
        """Get custom audiences."""
        body = {
            "advertiser_id": self.advertiser_id,
            "custom_audience_fields": [
                "custom_audience_id", "name", "description",
                "audience_size", "status"
            ]
        }

        response = self._make_request("POST", "dmp/custom_audience/get", body=body)

        return response.get('list', [])


# Singleton instance
_tiktok_api_instance: Optional[TikTokMarketingAPI] = None


def get_tiktok_api() -> Optional[TikTokMarketingAPI]:
    """Get or create TikTok API singleton."""
    global _tiktok_api_instance
    if _tiktok_api_instance is None:
        config = get_config()
        if config.tiktok.access_token:
            _tiktok_api_instance = TikTokMarketingAPI()
    return _tiktok_api_instance

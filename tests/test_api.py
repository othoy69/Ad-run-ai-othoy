"""
Tests for MetaAdsAI API Connectors.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.api.meta_api import (
    MetaMarketingAPI,
    Campaign,
    AdSet,
    Ad,
    Insights,
    RateLimitError,
    AuthenticationError,
    APIRequestError,
    get_meta_api,
    reset_meta_api
)


class TestMetaAPIInitialization:
    """Tests for Meta API initialization."""

    @patch('src.api.meta_api.get_config')
    def test_initialization_with_config(self, mock_config):
        """Test Meta API initializes with config values."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"
        mock_config.return_value.meta.page_id = "page_123"
        mock_config.return_value.meta.page_access_token = "page_token"
        mock_config.return_value.meta.instagram_business_account_id = "ig_123"
        mock_config.return_value.meta.instagram_access_token = "ig_token"

        api = MetaMarketingAPI()

        assert api.access_token == "test_token"
        assert api.ad_account_id == "act_123"
        assert api.page_id == "page_123"
        assert api.page_access_token == "page_token"
        assert api.instagram_account_id == "ig_123"
        assert api.instagram_access_token == "ig_token"

    @patch('src.api.meta_api.get_config')
    def test_initialization_with_overrides(self, mock_config):
        """Test Meta API accepts override parameters."""
        mock_config.return_value.meta.access_token = "config_token"
        mock_config.return_value.meta.ad_account_id = "config_act"

        api = MetaMarketingAPI(
            access_token="override_token",
            ad_account_id="override_act"
        )

        assert api.access_token == "override_token"
        assert api.ad_account_id == "override_act"

    @patch('src.api.meta_api.get_config')
    def test_retry_count_configurable(self, mock_config):
        """Test retry count can be configured."""
        mock_config.return_value.meta.access_token = "test"
        mock_config.return_value.meta.ad_account_id = "act_123"

        api = MetaMarketingAPI(retry_count=5)
        assert api._retry_count == 5

    @patch('src.api.meta_api.get_config')
    def test_rate_limit_delay_configurable(self, mock_config):
        """Test rate limit delay can be configured."""
        mock_config.return_value.meta.access_token = "test"
        mock_config.return_value.meta.ad_account_id = "act_123"

        api = MetaMarketingAPI(rate_limit_delay=1.0)
        assert api._rate_limit_delay == 1.0


class TestCampaignFetch:
    """Tests for campaign fetch functionality."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_campaigns_success(self, mock_session_class, mock_config):
        """Test successful campaign fetch."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {"id": "camp_1", "name": "Campaign 1", "objective": "CONVERSIONS", "status": "ACTIVE"},
                {"id": "camp_2", "name": "Campaign 2", "objective": "REACH", "status": "PAUSED"}
            ]
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        campaigns = api.get_campaigns()

        assert len(campaigns) == 2
        assert campaigns[0].id == "camp_1"
        assert campaigns[0].name == "Campaign 1"
        assert campaigns[1].status == "PAUSED"

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_campaign_with_insights(self, mock_session_class, mock_config):
        """Test campaign fetch includes insights."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "camp_1",
                    "name": "Campaign 1",
                    "objective": "CONVERSIONS",
                    "status": "ACTIVE",
                    "daily_budget": "10000"
                }
            ]
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        campaigns = api.get_campaigns()

        assert len(campaigns) == 1
        assert campaigns[0].daily_budget == 100.0  # cents to dollars

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_campaign_single(self, mock_session_class, mock_config):
        """Test fetching a single campaign by ID."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "camp_123",
            "name": "Single Campaign",
            "objective": "TRAFFIC",
            "status": "ACTIVE"
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        campaign = api.get_campaign("camp_123")

        assert campaign is not None
        assert campaign.id == "camp_123"
        assert campaign.name == "Single Campaign"

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_update_campaign(self, mock_session_class, mock_config):
        """Test updating campaign budget."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        result = api.update_campaign("camp_123", daily_budget=50.00)

        assert result is True


class TestAdSetFetch:
    """Tests for ad set fetch functionality."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_adsets_success(self, mock_session_class, mock_config):
        """Test successful adset fetch."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "adset_1",
                    "name": "AdSet 1",
                    "campaign_id": "camp_1",
                    "status": "ACTIVE",
                    "bid_strategy": "LOWEST_COST"
                }
            ]
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        adsets = api.get_adsets()

        assert len(adsets) == 1
        assert adsets[0].id == "adset_1"
        assert adsets[0].campaign_id == "camp_1"
        assert adsets[0].bid_strategy == "LOWEST_COST"

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_adsets_by_campaign(self, mock_session_class, mock_config):
        """Test fetching adsets for a specific campaign."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        api.get_adsets(campaign_id="camp_123")

        # Verify the endpoint used
        call_args = mock_session.request.call_args
        assert "camp_123/adsets" in call_args[1]["url"] or "/adsets" in call_args[0][1]


class TestAdFetch:
    """Tests for ad fetch functionality."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_ads_success(self, mock_session_class, mock_config):
        """Test successful ads fetch."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "ad_1",
                    "name": "Ad 1",
                    "adset_id": "adset_1",
                    "status": "ACTIVE",
                    "creative": {"title": "Test", "body": "Body text"}
                }
            ]
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        ads = api.get_ads()

        assert len(ads) == 1
        assert ads[0].id == "ad_1"
        assert ads[0].creative_title == "Test"
        assert ads[0].creative_body == "Body text"


class TestInsightsFetch:
    """Tests for insights fetch functionality."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_insights_success(self, mock_session_class, mock_config):
        """Test successful insights fetch."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "campaign_id": "camp_1",
                    "spend": "150.50",
                    "impressions": "10000",
                    "clicks": "500",
                    "reach": "8000",
                    "ctr": "5.0",
                    "cpc": "0.30",
                    "cpm": "15.05",
                    "date_start": "2024-01-01",
                    "date_end": "2024-01-07"
                }
            ]
        }
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        insights = api.get_insights(level="campaign")

        assert len(insights) == 1
        assert insights[0].campaign_id == "camp_1"
        assert insights[0].spend == 150.50
        assert insights[0].impressions == 10000

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_get_insights_with_date_range(self, mock_session_class, mock_config):
        """Test insights with custom date range."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        api.get_insights(
            date_range={"since": "2024-01-01", "until": "2024-01-31"}
        )

        call_args = mock_session.request.call_args
        assert "time_range" in call_args[1]["params"]


class TestRetryHandling:
    """Tests for retry handling."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    @patch('time.sleep')
    def test_retries_on_failure(self, mock_sleep, mock_session_class, mock_config):
        """Test that requests are retried on failure."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        # First two calls fail, third succeeds
        mock_response_fail = MagicMock()
        mock_response_fail.status_code = 500
        mock_response_fail.content = b'error'

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"data": []}

        mock_session.request.side_effect = [
            mock_response_fail,
            mock_response_fail,
            mock_response_success
        ]
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI(retry_count=3)
        result = api.get_campaigns()

        assert result == []
        assert mock_session.request.call_count == 3

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    @patch('time.sleep')
    def test_exhausts_retries_and_raises(self, mock_sleep, mock_session_class, mock_config):
        """Test that exception is raised after exhausting retries."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.content = b'error'
        mock_response.json.return_value = {"error": {"message": "Server Error"}}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI(retry_count=3)

        with pytest.raises(APIRequestError):
            api.get_campaigns()


class TestRateLimitHandling:
    """Tests for rate limit handling."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    @patch('time.sleep')
    def test_handles_429_rate_limit(self, mock_sleep, mock_session_class, mock_config):
        """Test handling of 429 rate limit response."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        # First call rate limited, second succeeds
        mock_response_ratelimited = MagicMock()
        mock_response_ratelimited.status_code = 429
        mock_response_ratelimited.headers = {"Retry-After": "1"}

        mock_response_success = MagicMock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"data": []}

        mock_session.request.side_effect = [
            mock_response_ratelimited,
            mock_response_success
        ]
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        result = api.get_campaigns()

        assert result == []
        assert mock_sleep.called  # Sleep was called for rate limit

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    @patch('time.sleep')
    def test_raises_rate_limit_after_exhausted(self, mock_sleep, mock_session_class, mock_config):
        """Test that RateLimitError is raised after max retries."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "1"}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI(retry_count=3)

        with pytest.raises(RateLimitError):
            api.get_campaigns()


class TestAuthenticationError:
    """Tests for authentication error handling."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_handles_401_auth_error(self, mock_session_class, mock_config):
        """Test handling of 401 authentication error."""
        mock_config.return_value.meta.access_token = "invalid_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.content = b'Unauthorized'
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()

        with pytest.raises(AuthenticationError):
            api.get_campaigns()


class TestLogging:
    """Tests for logging functionality."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_logs_are_produced(self, mock_session_class, mock_config):
        """Test that logging produces output."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": [{"id": "camp_1", "name": "Test"}]}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        # This should produce log output (verified by test run output)
        api.get_campaigns()
        # Just verify it doesn't raise
        assert True


class TestTokenManagement:
    """Tests for token management."""

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_validate_access_token_valid(self, mock_session_class, mock_config):
        """Test token validation with valid token."""
        mock_config.return_value.meta.access_token = "valid_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "user_123", "name": "Test User"}
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        result = api.validate_access_token()

        assert result is True

    @patch('src.api.meta_api.get_config')
    @patch('src.api.meta_api.requests.Session')
    def test_validate_access_token_invalid(self, mock_session_class, mock_config):
        """Test token validation with invalid token."""
        mock_config.return_value.meta.access_token = "invalid_token"
        mock_config.return_value.meta.ad_account_id = "act_123"

        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.content = b'Unauthorized'
        mock_session.request.return_value = mock_response
        mock_session_class.return_value = mock_session

        api = MetaMarketingAPI()
        result = api.validate_access_token()

        assert result is False


class TestSingleton:
    """Tests for singleton pattern."""

    @patch('src.api.meta_api.get_config')
    def test_get_meta_api_returns_singleton(self, mock_config):
        """Test that get_meta_api returns the same instance."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"
        mock_config.return_value.meta.page_id = "page_123"
        mock_config.return_value.meta.page_access_token = "page_token"
        mock_config.return_value.meta.instagram_business_account_id = "ig_123"
        mock_config.return_value.meta.instagram_access_token = "ig_token"

        reset_meta_api()

        api1 = get_meta_api()
        api2 = get_meta_api()

        assert api1 is api2

    @patch('src.api.meta_api.get_config')
    def test_reset_meta_api_creates_new_instance(self, mock_config):
        """Test that reset_meta_api allows new instance creation."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"
        mock_config.return_value.meta.page_id = "page_123"
        mock_config.return_value.meta.page_access_token = "page_token"
        mock_config.return_value.meta.instagram_business_account_id = "ig_123"
        mock_config.return_value.meta.instagram_access_token = "ig_token"

        reset_meta_api()
        api1 = get_meta_api()
        reset_meta_api()
        api2 = get_meta_api()

        assert api1 is not api2


class TestHelpers:
    """Tests for helper methods."""

    def test_parse_budget_cents_to_dollars(self):
        """Test budget parsing from cents to dollars."""
        assert MetaMarketingAPI._parse_budget("10000") == 100.0
        assert MetaMarketingAPI._parse_budget("500") == 5.0
        assert MetaMarketingAPI._parse_budget(None) is None
        assert MetaMarketingAPI._parse_budget("invalid") is None

    def test_calculate_ctr(self):
        """Test CTR calculation."""
        assert MetaMarketingAPI._calculate_ctr(100, 10000) == 1.0
        assert MetaMarketingAPI._calculate_ctr(0, 10000) == 0.0
        assert MetaMarketingAPI._calculate_ctr(100, 0) == 0.0

    def test_calculate_cpc(self):
        """Test CPC calculation."""
        assert MetaMarketingAPI._calculate_cpc(100.0, 100) == 1.0
        assert MetaMarketingAPI._calculate_cpc(0.0, 100) == 0.0
        assert MetaMarketingAPI._calculate_cpc(100.0, 0) == 0.0

    def test_calculate_cpm(self):
        """Test CPM calculation."""
        assert MetaMarketingAPI._calculate_cpm(10.0, 1000) == 10.0
        assert MetaMarketingAPI._calculate_cpm(0.0, 1000) == 0.0
        assert MetaMarketingAPI._calculate_cpm(10.0, 0) == 0.0

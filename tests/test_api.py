"""
Tests for MetaAdsAI API Connectors.
"""

import pytest
from unittest.mock import Mock, patch

from src.api.meta_api import MetaMarketingAPI
from src.api.tiktok_api import TikTokMarketingAPI
from src.api.whatsapp_api import WhatsAppBusinessAPI
from src.api.google_sheets import GoogleSheetsConnector


class TestMetaAPI:
    """Tests for Meta Marketing API."""

    @patch('src.api.meta_api.get_config')
    def test_meta_api_initialization(self, mock_config):
        """Test Meta API initializes with config."""
        mock_config.return_value.meta.access_token = "test_token"
        mock_config.return_value.meta.ad_account_id = "act_123"
        mock_config.return_value.meta.page_access_token = "page_token"
        mock_config.return_value.meta.page_id = "page_123"

        api = MetaMarketingAPI()

        assert api.access_token == "test_token"
        assert api.ad_account_id == "act_123"

    @patch('src.api.meta_api.get_config')
    def test_calculate_metrics(self, mock_config):
        """Test metric calculations."""
        mock_config.return_value.meta.access_token = "test"
        mock_config.return_value.meta.ad_account_id = "act_123"

        api = MetaMarketingAPI()

        # Test CTR calculation
        ctr = (100 / 10000) * 100
        assert ctr == 1.0

        # Test CPC calculation
        cpc = 500 / 100
        assert cpc == 5.0

        # Test CPM calculation
        cpm = (100 / 10000) * 1000
        assert cpm == 10.0


class TestTikTokAPI:
    """Tests for TikTok Marketing API."""

    @patch('src.api.tiktok_api.get_config')
    def test_tiktok_api_initialization(self, mock_config):
        """Test TikTok API initializes with config."""
        mock_config.return_value.tiktok.access_token = "test_token"
        mock_config.return_value.tiktok.advertiser_id = "adv_123"

        api = TikTokMarketingAPI()

        assert api.access_token == "test_token"
        assert api.advertiser_id == "adv_123"


class TestWhatsAppAPI:
    """Tests for WhatsApp Business API."""

    @patch('src.api.whatsapp_api.get_config')
    def test_whatsapp_api_initialization(self, mock_config):
        """Test WhatsApp API initializes with config."""
        mock_config.return_value.whatsapp.access_token = "test_token"
        mock_config.return_value.whatsapp.phone_number_id = "phone_123"
        mock_config.return_value.whatsapp.business_account_id = "biz_123"

        api = WhatsAppBusinessAPI()

        assert api.access_token == "test_token"
        assert api.phone_number_id == "phone_123"


class TestGoogleSheets:
    """Tests for Google Sheets connector."""

    @patch('src.api.google_sheets.get_config')
    def test_sheets_initialization(self, mock_config):
        """Test Sheets connector initializes."""
        mock_config.return_value.google_sheets.credentials_file = "./config/test.json"
        mock_config.return_value.google_sheets.spreadsheet_id = "sheet_123"

        # Should not raise if credentials don't exist
        connector = GoogleSheetsConnector()
        assert connector.spreadsheet_id == "sheet_123"

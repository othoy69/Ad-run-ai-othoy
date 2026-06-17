"""
Dashboards Module for MetaAdsAI - Phase 4 Complete.
"""

from src.dashboards.analytics import (
    AnalyticsDashboard,
    CampaignMetrics,
    WhatsAppMetrics,
    ReportGenerator,
    get_dashboard
)
from src.dashboards.api import analytics_bp

__all__ = [
    'AnalyticsDashboard',
    'CampaignMetrics',
    'WhatsAppMetrics',
    'ReportGenerator',
    'get_dashboard',
    'analytics_bp',
]

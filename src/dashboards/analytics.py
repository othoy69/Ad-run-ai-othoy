"""
Analytics Dashboard for MetaAdsAI
Tracks spend, reach, impressions, CTR, CPC, CPM, WhatsApp conversations.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logging_system import get_analytics_logger

logger = get_analytics_logger()


@dataclass
class CampaignMetrics:
    """Campaign performance metrics."""
    campaign_id: str
    campaign_name: str
    platform: str
    spend: float = 0.0
    impressions: int = 0
    reach: int = 0
    clicks: int = 0
    ctr: float = 0.0
    cpc: float = 0.0
    cpm: float = 0.0
    conversions: int = 0
    cpa: float = 0.0
    roas: float = 0.0
    frequency: float = 1.0
    date_start: str = ""
    date_end: str = ""


@dataclass
class WhatsAppMetrics:
    """WhatsApp Business metrics."""
    date: str
    conversations_started: int = 0
    conversations_ended: int = 0
    messages_sent: int = 0
    messages_received: int = 0
    cost_per_conversation: float = 0.0
    total_cost: float = 0.0
    response_rate: float = 0.0


@dataclass
class DashboardData:
    """Complete dashboard data."""
    date_range: Dict[str, str]
    total_spend: float
    total_impressions: int
    total_reach: int
    total_clicks: int
    avg_ctr: float
    avg_cpc: float
    avg_cpm: float
    total_conversations: int
    cost_per_conversation: float
    campaigns: List[CampaignMetrics]
    whatsapp_metrics: List[WhatsAppMetrics]


class AnalyticsDashboard:
    """Analytics dashboard for marketing performance."""

    def __init__(self, data_dir: str = "./data/analytics"):
        self.data_dir = Path(data_dir)
        self.metrics_file = self.data_dir / "metrics.json"
        self.reports_file = self.data_dir / "reports.json"
        self._ensure_dir()

    def _ensure_dir(self):
        """Ensure data directory exists."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def calculate_metrics(
        self,
        spend: float,
        impressions: int,
        reach: int,
        clicks: int,
        conversions: int = 0,
        revenue: float = 0.0
    ) -> Dict[str, float]:
        """Calculate derived metrics."""
        metrics = {
            'spend': spend,
            'impressions': impressions,
            'reach': reach,
            'clicks': clicks,
            'conversions': conversions,
            'revenue': revenue
        }

        # CTR
        if impressions > 0:
            metrics['ctr'] = round((clicks / impressions) * 100, 2)
        else:
            metrics['ctr'] = 0.0

        # CPC
        if clicks > 0:
            metrics['cpc'] = round(spend / clicks, 2)
        else:
            metrics['cpc'] = 0.0

        # CPM
        if impressions > 0:
            metrics['cpm'] = round((spend / impressions) * 1000, 2)
        else:
            metrics['cpm'] = 0.0

        # CPA
        if conversions > 0:
            metrics['cpa'] = round(spend / conversions, 2)
        else:
            metrics['cpa'] = 0.0

        # Frequency
        if reach > 0:
            metrics['frequency'] = round(impressions / reach, 2)
        else:
            metrics['frequency'] = 1.0

        # ROAS
        if spend > 0:
            metrics['roas'] = round(revenue / spend, 2)
        else:
            metrics['roas'] = 0.0

        return metrics

    def aggregate_metrics(
        self,
        campaigns: List[Dict]
    ) -> Dict[str, Any]:
        """Aggregate metrics across campaigns."""
        total_spend = sum(c.get('spend', 0) for c in campaigns)
        total_impressions = sum(c.get('impressions', 0) for c in campaigns)
        total_reach = sum(c.get('reach', 0) for c in campaigns)
        total_clicks = sum(c.get('clicks', 0) for c in campaigns)
        total_conversions = sum(c.get('conversions', 0) for c in campaigns)
        total_revenue = sum(c.get('revenue', 0) for c in campaigns)

        metrics = self.calculate_metrics(
            total_spend,
            total_impressions,
            total_reach,
            total_clicks,
            total_conversions,
            total_revenue
        )

        metrics['campaign_count'] = len(campaigns)
        metrics['avg_frequency'] = round(total_impressions / total_reach, 2) if total_reach > 0 else 1.0

        return metrics

    def get_campaign_performance(
        self,
        campaigns: List[Dict]
    ) -> List[CampaignMetrics]:
        """Get performance data for each campaign."""
        results = []

        for campaign in campaigns:
            metrics = self.calculate_metrics(
                campaign.get('spend', 0),
                campaign.get('impressions', 0),
                campaign.get('reach', 0),
                campaign.get('clicks', 0),
                campaign.get('conversions', 0),
                campaign.get('revenue', 0)
            )

            results.append(CampaignMetrics(
                campaign_id=campaign.get('id', ''),
                campaign_name=campaign.get('name', ''),
                platform=campaign.get('platform', 'meta'),
                spend=metrics['spend'],
                impressions=metrics['impressions'],
                reach=metrics['reach'],
                clicks=metrics['clicks'],
                ctr=metrics['ctr'],
                cpc=metrics['cpc'],
                cpm=metrics['cpm'],
                conversions=metrics['conversions'],
                cpa=metrics['cpa'],
                roas=metrics['roas'],
                frequency=metrics['frequency'],
                date_start=campaign.get('date_start', ''),
                date_end=campaign.get('date_end', '')
            ))

        return sorted(results, key=lambda x: x.spend, reverse=True)

    def calculate_whatsapp_metrics(
        self,
        conversations: int,
        messages_sent: int,
        messages_received: int,
        cost: float
    ) -> WhatsAppMetrics:
        """Calculate WhatsApp-specific metrics."""
        cost_per_conv = round(cost / conversations, 2) if conversations > 0 else 0.0
        response_rate = round((messages_received / messages_sent) * 100, 2) if messages_sent > 0 else 0.0

        return WhatsAppMetrics(
            date=datetime.now().strftime('%Y-%m-%d'),
            conversations_started=conversations,
            conversations_ended=0,
            messages_sent=messages_sent,
            messages_received=messages_received,
            cost_per_conversation=cost_per_conv,
            total_cost=cost,
            response_rate=response_rate
        )

    def generate_daily_report(
        self,
        campaigns: List[Dict],
        whatsapp_data: Optional[Dict] = None,
        date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate daily performance report."""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        # Aggregate metrics
        agg_metrics = self.aggregate_metrics(campaigns)

        # WhatsApp metrics
        whatsapp_metrics = None
        if whatsapp_data:
            whatsapp_metrics = self.calculate_whatsapp_metrics(
                whatsapp_data.get('conversations', 0),
                whatsapp_data.get('messages_sent', 0),
                whatsapp_data.get('messages_received', 0),
                whatsapp_data.get('cost', 0)
            )

        report = {
            'date': date,
            'generated_at': datetime.now().isoformat(),
            'metrics': agg_metrics,
            'campaigns': self.get_campaign_performance(campaigns),
            'whatsapp': whatsapp_metrics.__dict__ if whatsapp_metrics else None,
            'total_cost_per_conversation': (
                agg_metrics['spend'] / whatsapp_data.get('conversations', 1)
                if whatsapp_data and whatsapp_data.get('conversations', 0) > 0
                else 0.0
            )
        }

        self._save_report(date, report)
        return report

    def _save_report(self, date: str, report: Dict):
        """Save report to file."""
        reports = {}
        if self.reports_file.exists():
            with open(self.reports_file, 'r', encoding='utf-8') as f:
                reports = json.load(f)

        reports[date] = report

        with open(self.reports_file, 'w', encoding='utf-8') as f:
            json.dump(reports, f, ensure_ascii=False, indent=2)

    def get_report(self, date: str) -> Optional[Dict]:
        """Get report for specific date."""
        if self.reports_file.exists():
            with open(self.reports_file, 'r', encoding='utf-8') as f:
                reports = json.load(f)
                return reports.get(date)
        return None

    def get_date_range_report(
        self,
        start_date: str,
        end_date: str
    ) -> List[Dict]:
        """Get reports for date range."""
        reports = []
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        current = start
        while current <= end:
            date_str = current.strftime('%Y-%m-%d')
            report = self.get_report(date_str)
            if report:
                reports.append(report)
            current += timedelta(days=1)

        return reports

    def get_trend_analysis(
        self,
        campaigns: List[Dict],
        days: int = 7
    ) -> Dict[str, Any]:
        """Analyze trends over time."""
        # Calculate daily averages
        daily_data = self.get_date_range_report(
            (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d'),
            datetime.now().strftime('%Y-%m-%d')
        )

        if not daily_data:
            # Calculate from provided campaigns
            avg_spend = sum(c.get('spend', 0) for c in campaigns) / max(len(campaigns), 1)
            avg_impressions = sum(c.get('impressions', 0) for c in campaigns) / max(len(campaigns), 1)
            avg_ctr = sum(c.get('ctr', 0) for c in campaigns) / max(len(campaigns), 1)
        else:
            avg_spend = sum(r.get('metrics', {}).get('spend', 0) for r in daily_data) / len(daily_data)
            avg_impressions = sum(r.get('metrics', {}).get('impressions', 0) for r in daily_data) / len(daily_data)
            avg_ctr = sum(r.get('metrics', {}).get('ctr', 0) for r in daily_data) / len(daily_data)

        return {
            'period_days': days,
            'avg_daily_spend': round(avg_spend, 2),
            'avg_daily_impressions': round(avg_impressions, 0),
            'avg_ctr': round(avg_ctr, 2),
            'projected_weekly_spend': round(avg_spend * 7, 2),
            'projected_monthly_spend': round(avg_spend * 30, 2)
        }


class ReportGenerator:
    """Generates formatted reports for export."""

    def __init__(self):
        self.dashboard = AnalyticsDashboard()

    def generate_executive_summary(
        self,
        campaigns: List[Dict],
        whatsapp_data: Optional[Dict] = None
    ) -> str:
        """Generate executive summary text."""
        metrics = self.dashboard.aggregate_metrics(campaigns)

        summary = f"""
📊 Executive Summary
{'='*50}

📅 Date: {datetime.now().strftime('%Y-%m-%d')}

💰 Spend Summary
   Total Spend: ${metrics['spend']:,.2f}
   Daily Average: ${metrics['spend'] / max(len(campaigns), 1):,.2f}

👁️ Reach & Impressions
   Total Impressions: {metrics['impressions']:,}
   Total Reach: {metrics['reach']:,}
   Avg Frequency: {metrics['frequency']:.2f}

🖱️ Engagement
   Total Clicks: {metrics['clicks']:,}
   CTR: {metrics['ctr']:.2f}%
   CPC: ${metrics['cpc']:.2f}
   CPM: ${metrics['cpm']:.2f}

🎯 Conversions
   Total Conversions: {metrics['conversions']:,}
   CPA: ${metrics['cpa']:.2f}
   Revenue: ${metrics.get('revenue', 0):,.2f}
   ROAS: {metrics['roas']:.2f}x

💬 WhatsApp
"""

        if whatsapp_data:
            summary += f"""   Conversations: {whatsapp_data.get('conversations', 0):,}
   Cost/Conversation: ${whatsapp_data.get('cost', 0) / max(whatsapp_data.get('conversations', 1), 1):.2f}
"""
        else:
            summary += "   No WhatsApp data available\n"

        summary += f"""
{'='*50}
Generated by MetaAdsAI
"""

        return summary

    def generate_campaign_comparison(
        self,
        campaigns: List[Dict]
    ) -> List[List[str]]:
        """Generate campaign comparison data for export."""
        headers = [
            "Campaign",
            "Platform",
            "Spend",
            "Impressions",
            "Reach",
            "CTR",
            "CPC",
            "CPM",
            "Conversions",
            "CPA",
            "ROAS"
        ]

        rows = [headers]

        for campaign in campaigns:
            metrics = self.dashboard.calculate_metrics(
                campaign.get('spend', 0),
                campaign.get('impressions', 0),
                campaign.get('reach', 0),
                campaign.get('clicks', 0),
                campaign.get('conversions', 0),
                campaign.get('revenue', 0)
            )

            rows.append([
                campaign.get('name', ''),
                campaign.get('platform', ''),
                f"${metrics['spend']:,.2f}",
                f"{metrics['impressions']:,}",
                f"{metrics['reach']:,}",
                f"{metrics['ctr']:.2f}%",
                f"${metrics['cpc']:.2f}",
                f"${metrics['cpm']:.2f}",
                str(metrics['conversions']),
                f"${metrics['cpa']:.2f}",
                f"{metrics['roas']:.2f}x"
            ])

        return rows


# Singleton
_dashboard_instance: Optional[AnalyticsDashboard] = None


def get_dashboard() -> AnalyticsDashboard:
    """Get analytics dashboard singleton."""
    global _dashboard_instance
    if _dashboard_instance is None:
        _dashboard_instance = AnalyticsDashboard()
    return _dashboard_instance

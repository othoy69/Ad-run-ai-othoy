"""
Analytics API Routes for MetaAdsAI Dashboard.
"""

from datetime import datetime, timedelta
from typing import List, Optional

from flask import Blueprint, jsonify, request

from src.api import get_meta_api, get_tiktok_api, get_sheets
from src.config import get_config
from src.dashboards.analytics import AnalyticsDashboard, ReportGenerator, get_dashboard
from src.utils.logging_system import get_analytics_logger

logger = get_analytics_logger()

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@analytics_bp.route('/overview')
def get_overview():
    """Get analytics overview."""
    dashboard = get_dashboard()

    # Get date range from query params
    days = request.args.get('days', 7, type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if not start_date:
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')

    # Get campaigns from APIs
    campaigns = _fetch_campaigns(start_date, end_date)

    # Aggregate metrics
    metrics = dashboard.aggregate_metrics(campaigns)

    # Get campaign performance
    performance = dashboard.get_campaign_performance(campaigns)

    return jsonify({
        'date_range': {'start': start_date, 'end': end_date},
        'metrics': metrics,
        'campaigns': [c.__dict__ for c in performance],
        'trends': dashboard.get_trend_analysis(campaigns, days)
    })


@analytics_bp.route('/campaigns')
def get_campaigns():
    """Get all campaign data."""
    days = request.args.get('days', 7, type=int)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    campaigns = _fetch_campaigns(start_date, end_date)
    dashboard = get_dashboard()
    performance = dashboard.get_campaign_performance(campaigns)

    return jsonify({
        'campaigns': [c.__dict__ for c in performance],
        'count': len(performance)
    })


@analytics_bp.route('/campaigns/<campaign_id>')
def get_campaign(campaign_id):
    """Get specific campaign details."""
    dashboard = get_dashboard()
    days = request.args.get('days', 7, type=int)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    campaigns = _fetch_campaigns(start_date, end_date)

    for campaign in campaigns:
        if campaign.get('id') == campaign_id:
            metrics = dashboard.calculate_metrics(
                campaign.get('spend', 0),
                campaign.get('impressions', 0),
                campaign.get('reach', 0),
                campaign.get('clicks', 0),
                campaign.get('conversions', 0),
                campaign.get('revenue', 0)
            )
            return jsonify({
                'campaign': campaign,
                'metrics': metrics
            })

    return jsonify({'error': 'Campaign not found'}), 404


@analytics_bp.route('/daily-report')
def get_daily_report():
    """Get daily report."""
    dashboard = get_dashboard()
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))

    # Check cache
    report = dashboard.get_report(date)

    if not report:
        # Generate new report
        start_date = date
        end_date = date
        campaigns = _fetch_campaigns(start_date, end_date)

        # WhatsApp data (would come from WhatsApp API in production)
        whatsapp_data = _fetch_whatsapp_metrics(date)

        report = dashboard.generate_daily_report(campaigns, whatsapp_data, date)

    return jsonify(report)


@analytics_bp.route('/trend')
def get_trends():
    """Get trend analysis."""
    dashboard = get_dashboard()
    days = request.args.get('days', 30, type=int)

    campaigns = _fetch_campaigns(
        (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d'),
        datetime.now().strftime('%Y-%m-%d')
    )

    trends = dashboard.get_trend_analysis(campaigns, days)

    return jsonify(trends)


@analytics_bp.route('/whatsapp')
def get_whatsapp_analytics():
    """Get WhatsApp-specific analytics."""
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    days = request.args.get('days', 7, type=int)

    # Get WhatsApp metrics
    metrics = _fetch_whatsapp_metrics(date)

    dashboard = get_dashboard()

    if metrics:
        whatsapp_metrics = dashboard.calculate_whatsapp_metrics(
            metrics.get('conversations', 0),
            metrics.get('messages_sent', 0),
            metrics.get('messages_received', 0),
            metrics.get('cost', 0)
        )
        return jsonify(whatsapp_metrics.__dict__)

    return jsonify({
        'date': date,
        'conversations_started': 0,
        'messages_sent': 0,
        'messages_received': 0,
        'cost_per_conversation': 0,
        'total_cost': 0,
        'response_rate': 0
    })


@analytics_bp.route('/report/executive')
def get_executive_report():
    """Get executive summary report."""
    days = request.args.get('days', 7, type=int)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    campaigns = _fetch_campaigns(start_date, end_date)
    whatsapp_data = _fetch_whatsapp_metrics(end_date)

    generator = ReportGenerator()
    summary = generator.generate_executive_summary(campaigns, whatsapp_data)

    return jsonify({
        'summary': summary,
        'date_range': {'start': start_date, 'end': end_date}
    })


@analytics_bp.route('/report/export')
def export_report():
    """Export report to Google Sheets."""
    sheets = get_sheets()

    if not sheets:
        return jsonify({'error': 'Google Sheets not configured'}), 400

    days = request.args.get('days', 7, type=int)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    campaigns = _fetch_campaigns(start_date, end_date)

    generator = ReportGenerator()
    report_data = generator.generate_campaign_comparison(campaigns)

    # Write to Google Sheets
    sheet_name = f"Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    sheets.create_sheet(sheet_name)
    sheets.write_range(f"{sheet_name}!A1", report_data)

    return jsonify({
        'success': True,
        'sheet_name': sheet_name
    })


def _fetch_campaigns(start_date: str, end_date: str) -> List[dict]:
    """Fetch campaigns from all platforms."""
    campaigns = []

    # Meta campaigns
    meta_api = get_meta_api()
    if meta_api:
        try:
            meta_metrics = meta_api.get_campaign_metrics({
                'since': start_date,
                'until': end_date
            })

            for metric in meta_metrics:
                campaigns.append({
                    'id': metric.campaign_id,
                    'name': metric.campaign_name,
                    'platform': 'meta',
                    'spend': metric.spend,
                    'impressions': metric.impressions,
                    'reach': metric.reach,
                    'clicks': metric.clicks,
                    'ctr': metric.ctr,
                    'cpc': metric.cpc,
                    'cpm': metric.cpm
                })
        except Exception as e:
            logger.error(f"Failed to fetch Meta campaigns: {e}")

    # TikTok campaigns
    tiktok_api = get_tiktok_api()
    if tiktok_api:
        try:
            tiktok_reports = tiktok_api.get_campaign_reports({
                'start_date': start_date,
                'end_date': end_date
            })

            for report in tiktok_reports:
                campaigns.append({
                    'id': report.campaign_id,
                    'name': report.campaign_name,
                    'platform': 'tiktok',
                    'spend': report.spend,
                    'impressions': report.impressions,
                    'reach': report.reach,
                    'clicks': report.clicks,
                    'ctr': report.ctr,
                    'cpc': report.cpc,
                    'cpm': report.cpm
                })
        except Exception as e:
            logger.error(f"Failed to fetch TikTok campaigns: {e}")

    return campaigns


def _fetch_whatsapp_metrics(date: str) -> dict:
    """Fetch WhatsApp metrics (mock implementation)."""
    # In production, this would call the WhatsApp Business API
    return {
        'conversations': 45,
        'messages_sent': 120,
        'messages_received': 95,
        'cost': 2.50
    }

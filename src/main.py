"""
MetaAdsAI - Main Entry Point
Complete marketing automation platform for Bangladeshi expats.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config
from src.utils.logging_system import Logger, get_logger


def initialize():
    """Initialize the application."""
    # Load configuration
    config = load_config()

    # Initialize logging
    Logger.initialize({
        'logging': {
            'level': config.logging.level,
            'file': config.logging.file,
            'format': config.logging.format,
            'enable_console': config.logging.enable_console
        }
    })

    logger = get_logger('MetaAdsAI')
    logger.info("MetaAdsAI initialized", extra={
        'environment': config.environment,
        'version': '1.0.0'
    })

    return config


def create_app():
    """Create Flask application with all blueprints."""
    from flask import Flask

    from src.landing_page.server import create_app as create_landing_app
    from src.dashboards.api import analytics_bp
    from src.ai.api import ai_bp

    app = create_landing_app()

    # Register additional blueprints
    app.register_blueprint(analytics_bp)
    app.register_blueprint(ai_bp)

    return app


def run_landing_page():
    """Run the landing page server."""
    from src.landing_page.server import run_server
    run_server(host='0.0.0.0', port=5000, debug=True)


def run_social_scheduler():
    """Run the social media scheduler."""
    from src.social.poster import get_auto_poster
    from src.social.scheduler import get_social_scheduler

    logger = get_logger('MetaAdsAI')

    def scheduled_post():
        poster = get_auto_poster()
        results = poster.run_scheduled_post()
        logger.info(f"Scheduled post completed: {len(results)} posts")

    scheduler = get_social_scheduler()
    scheduler.setup_default_schedule(scheduled_post)
    scheduler.start(blocking=True)


def run_analytics_sync():
    """Run analytics synchronization."""
    from src.dashboards.analytics import get_dashboard
    from src.api import get_meta_api, get_tiktok_api, get_sheets

    logger = get_logger('MetaAdsAI')

    dashboard = get_dashboard()
    meta_api = get_meta_api()
    tiktok_api = get_tiktok_api()
    sheets = get_sheets()

    # Fetch and aggregate metrics
    try:
        campaigns = []

        if meta_api:
            meta_metrics = meta_api.get_campaign_metrics()
            for m in meta_metrics:
                campaigns.append({
                    'id': m.campaign_id,
                    'name': m.campaign_name,
                    'platform': 'meta',
                    'spend': m.spend,
                    'impressions': m.impressions,
                    'reach': m.reach,
                    'clicks': m.clicks,
                    'ctr': m.ctr,
                    'cpc': m.cpc,
                    'cpm': m.cpm
                })

        if tiktok_api:
            tiktok_metrics = tiktok_api.get_campaign_reports()
            for m in tiktok_metrics:
                campaigns.append({
                    'id': m.campaign_id,
                    'name': m.campaign_name,
                    'platform': 'tiktok',
                    'spend': m.spend,
                    'impressions': m.impressions,
                    'reach': m.reach,
                    'clicks': m.clicks,
                    'ctr': m.ctr,
                    'cpc': m.cpc,
                    'cpm': m.cpm
                })

        # Generate report
        report = dashboard.generate_daily_report(campaigns)
        logger.info(f"Analytics report generated: {report.get('metrics', {})}")

        # Sync to Google Sheets
        if sheets:
            sheets.write_daily_report({
                c['name']: c for c in campaigns
            })
            logger.info("Report synced to Google Sheets")

    except Exception as e:
        logger.error(f"Analytics sync failed: {e}")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='MetaAdsAI - Marketing Automation Platform')
    parser.add_argument('command', choices=[
        'server', 'social', 'analytics', 'all'
    ], help='Command to run')
    parser.add_argument('--port', type=int, default=5000, help='Server port')
    parser.add_argument('--host', default='0.0.0.0', help='Server host')

    args = parser.parse_args()

    config = initialize()
    logger = get_logger('MetaAdsAI')

    if args.command == 'server':
        logger.info("Starting landing page server...")
        from src.landing_page.server import run_server
        run_server(host=args.host, port=args.port, debug=True)

    elif args.command == 'social':
        logger.info("Starting social media scheduler...")
        run_social_scheduler()

    elif args.command == 'analytics':
        logger.info("Running analytics sync...")
        run_analytics_sync()

    elif args.command == 'all':
        logger.info("Starting all services...")
        run_landing_page()


if __name__ == "__main__":
    main()

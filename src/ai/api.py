"""
AI Recommendation API Routes for MetaAdsAI.
"""

from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request

from src.api import get_meta_api, get_tiktok_api
from src.ai.recommendation_engine import AIRecommendationEngine, get_ai_engine
from src.utils.logging_system import get_ai_logger

logger = get_ai_logger()

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')


@ai_bp.route('/analyze/creative', methods=['POST'])
def analyze_creative():
    """Analyze a specific creative."""
    data = request.get_json()

    creative_id = data.get('creative_id')
    creative_name = data.get('creative_name', 'Unnamed')
    metrics = data.get('metrics', {})

    engine = get_ai_engine()
    analysis = engine.analyze_creative(creative_id, creative_name, metrics)

    return jsonify({
        'creative_id': analysis.creative_id,
        'creative_name': analysis.creative_name,
        'performance_score': analysis.performance_score,
        'verdict': analysis.verdict,
        'metrics': {
            'ctr': analysis.ctr,
            'conversion_rate': analysis.conversion_rate,
            'cpa': analysis.cpa,
            'roas': analysis.roas,
            'spend': analysis.spend,
            'impressions': analysis.impressions
        },
        'recommendations': analysis.recommendations,
        'confidence': analysis.confidence
    })


@ai_bp.route('/analyze/saturation', methods=['POST'])
def analyze_saturation():
    """Analyze audience saturation."""
    data = request.get_json()

    audience_id = data.get('audience_id')
    audience_name = data.get('audience_name', 'Unnamed Audience')
    metrics = data.get('metrics', {})

    engine = get_ai_engine()
    analysis = engine.detect_audience_saturation(audience_id, audience_name, metrics)

    return jsonify({
        'audience_id': analysis.audience_id,
        'audience_name': analysis.audience_name,
        'saturation_level': analysis.saturation_level,
        'is_saturated': analysis.is_saturated,
        'frequency_trend': analysis.frequency_trend,
        'conversion_trend': analysis.conversion_trend,
        'recommendations': analysis.recommendations,
        'expansion_suggestions': analysis.expansion_suggestions
    })


@ai_bp.route('/analyze/frequency', methods=['POST'])
def analyze_frequency():
    """Analyze frequency issues."""
    data = request.get_json()

    campaign_id = data.get('campaign_id')
    metrics = data.get('metrics', {})

    engine = get_ai_engine()
    analysis = engine.analyze_frequency(campaign_id, metrics)

    return jsonify({
        'campaign_id': analysis.campaign_id,
        'average_frequency': analysis.average_frequency,
        'optimal_frequency': analysis.optimal_frequency,
        'frequency_cap_suggestion': analysis.frequency_cap_suggestion,
        'is_frequency_problem': analysis.is_frequency_problem,
        'fatigue_signals': analysis.fatigue_signals,
        'recommendations': analysis.recommendations
    })


@ai_bp.route('/recommend/budget', methods=['POST'])
def recommend_budget():
    """Get budget recommendations."""
    data = request.get_json()
    campaigns = data.get('campaigns', [])

    engine = get_ai_engine()
    recommendations = engine.recommend_budget_actions(campaigns)

    return jsonify({
        'recommendations': [
            {
                'campaign_id': r.campaign_id,
                'campaign_name': r.campaign_name,
                'current_budget': r.current_budget,
                'action': r.action,
                'recommended_budget': r.recommended_budget,
                'percentage_change': r.percentage_change,
                'priority': r.priority,
                'reason': r.reason,
                'confidence': r.confidence
            }
            for r in recommendations
        ]
    })


@ai_bp.route('/report/full')
def get_full_report():
    """Generate and return full optimization report."""
    days = request.args.get('days', 7, type=int)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')

    # Fetch campaign data
    campaigns = _fetch_all_campaigns(start_date, end_date)

    # Generate report
    engine = get_ai_engine()
    report = engine.generate_optimization_report(campaigns, start_date, end_date)

    return jsonify({
        'generated_at': report.generated_at,
        'period': {
            'start': report.period_start,
            'end': report.period_end
        },
        'campaigns_analyzed': report.campaigns_analyzed,
        'summary': report.summary,
        'creative_analyses': [
            {
                'creative_id': c.creative_id,
                'creative_name': c.creative_name,
                'performance_score': c.performance_score,
                'verdict': c.verdict,
                'metrics': {
                    'ctr': c.ctr,
                    'conversion_rate': c.conversion_rate,
                    'cpa': c.cpa,
                    'roas': c.roas,
                    'spend': c.spend,
                    'impressions': c.impressions
                },
                'recommendations': c.recommendations,
                'confidence': c.confidence
            }
            for c in report.creative_analyses
        ],
        'saturation_analyses': [
            {
                'audience_id': s.audience_id,
                'audience_name': s.audience_name,
                'saturation_level': s.saturation_level,
                'is_saturated': s.is_saturated,
                'frequency_trend': s.frequency_trend,
                'conversion_trend': s.conversion_trend,
                'recommendations': s.recommendations,
                'expansion_suggestions': s.expansion_suggestions
            }
            for s in report.saturation_analyses
        ],
        'frequency_analyses': [
            {
                'campaign_id': f.campaign_id,
                'average_frequency': f.average_frequency,
                'optimal_frequency': f.optimal_frequency,
                'frequency_cap_suggestion': f.frequency_cap_suggestion,
                'is_frequency_problem': f.is_frequency_problem,
                'fatigue_signals': f.fatigue_signals,
                'recommendations': f.recommendations
            }
            for f in report.frequency_analyses
        ],
        'budget_recommendations': [
            {
                'campaign_id': r.campaign_id,
                'campaign_name': r.campaign_name,
                'current_budget': r.current_budget,
                'action': r.action,
                'recommended_budget': r.recommended_budget,
                'percentage_change': r.percentage_change,
                'priority': r.priority,
                'reason': r.reason,
                'confidence': r.confidence
            }
            for r in report.budget_recommendations
        ]
    })


@ai_bp.route('/report/summary')
def get_summary():
    """Get quick summary of AI insights."""
    engine = get_ai_engine()
    latest = engine.get_latest_recommendations()

    if latest:
        return jsonify({
            'generated_at': latest.get('generated_at'),
            'summary': latest.get('summary', {}),
            'top_recommendations': latest.get('budget_recommendations', [])[:5]
        })

    return jsonify({
        'message': 'No analysis available. Run full report first.'
    })


@ai_bp.route('/apply-budget', methods=['POST'])
def apply_budget_recommendation():
    """Apply a budget recommendation to a campaign."""
    data = request.get_json()
    campaign_id = data.get('campaign_id')
    recommended_budget = data.get('recommended_budget')
    platform = data.get('platform', 'meta')

    success = False
    message = ""

    try:
        if platform == 'meta':
            meta_api = get_meta_api()
            if meta_api:
                success = meta_api.update_campaign_budget(campaign_id, daily_budget=recommended_budget)
                message = "Budget updated successfully" if success else "Failed to update budget"
        elif platform == 'tiktok':
            tiktok_api = get_tiktok_api()
            if tiktok_api:
                success = tiktok_api.update_campaign(campaign_id, {'budget': str(recommended_budget)})
                message = "Budget updated successfully" if success else "Failed to update budget"

    except Exception as e:
        logger.error(f"Failed to apply budget: {e}")
        message = str(e)

    return jsonify({
        'success': success,
        'message': message,
        'campaign_id': campaign_id,
        'new_budget': recommended_budget
    })


def _fetch_all_campaigns(start_date: str, end_date: str) -> list:
    """Fetch all campaign data from connected platforms."""
    campaigns = []

    # Meta campaigns
    meta_api = get_meta_api()
    if meta_api:
        try:
            meta_campaigns = meta_api.get_campaigns(
                date_preset="custom",
                fields=["id", "name", "status", "insights{impressions,reach,clicks,spend,ctr,cpc,cpm}"]
            )

            for camp in meta_campaigns:
                insights = camp.get('insights', {}).get('data', [{}])[0]
                campaigns.append({
                    'id': camp.get('id'),
                    'name': camp.get('name'),
                    'platform': 'meta',
                    'spend': float(insights.get('spend', 0)),
                    'impressions': int(insights.get('impressions', 0)),
                    'reach': int(insights.get('reach', 0)),
                    'clicks': int(insights.get('clicks', 0)),
                    'budget': float(camp.get('daily_budget', 0)) * 30,
                    'creatives': [],
                    'audiences': []
                })
        except Exception as e:
            logger.error(f"Failed to fetch Meta campaigns: {e}")

    # TikTok campaigns
    tiktok_api = get_tiktok_api()
    if tiktok_api:
        try:
            tiktok_campaigns = tiktok_api.get_campaigns()

            for camp in tiktok_campaigns:
                campaigns.append({
                    'id': camp.campaign_id,
                    'name': camp.campaign_name,
                    'platform': 'tiktok',
                    'spend': camp.budget,
                    'impressions': 0,
                    'reach': 0,
                    'clicks': 0,
                    'budget': camp.budget,
                    'creatives': [],
                    'audiences': []
                })
        except Exception as e:
            logger.error(f"Failed to fetch TikTok campaigns: {e}")

    return campaigns

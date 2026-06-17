"""
Tests for MetaAdsAI Analytics.
"""

import pytest
from datetime import datetime

from src.dashboards.analytics import AnalyticsDashboard
from src.ai.recommendation_engine import AIRecommendationEngine


class TestAnalyticsDashboard:
    """Tests for Analytics Dashboard."""

    def test_calculate_metrics(self):
        """Test metric calculations."""
        dashboard = AnalyticsDashboard()

        metrics = dashboard.calculate_metrics(
            spend=100.0,
            impressions=10000,
            reach=5000,
            clicks=200,
            conversions=10,
            revenue=500.0
        )

        assert metrics['spend'] == 100.0
        assert metrics['impressions'] == 10000
        assert metrics['reach'] == 5000
        assert metrics['clicks'] == 200
        assert metrics['ctr'] == 2.0  # (200/10000)*100
        assert metrics['cpc'] == 0.5  # 100/200
        assert metrics['cpm'] == 10.0  # (100/10000)*1000
        assert metrics['cpa'] == 10.0  # 100/10
        assert metrics['roas'] == 5.0  # 500/100
        assert metrics['frequency'] == 2.0  # 10000/5000

    def test_aggregate_metrics(self):
        """Test aggregating metrics across campaigns."""
        dashboard = AnalyticsDashboard()

        campaigns = [
            {'spend': 50, 'impressions': 5000, 'reach': 2500, 'clicks': 100, 'conversions': 5, 'revenue': 250},
            {'spend': 100, 'impressions': 10000, 'reach': 5000, 'clicks': 200, 'conversions': 10, 'revenue': 500}
        ]

        agg = dashboard.aggregate_metrics(campaigns)

        assert agg['spend'] == 150
        assert agg['impressions'] == 15000
        assert agg['reach'] == 7500
        assert agg['clicks'] == 300
        assert agg['conversions'] == 15
        assert agg['campaign_count'] == 2


class TestAIRecommendationEngine:
    """Tests for AI Recommendation Engine."""

    def test_performance_score_winning(self):
        """Test winning creative detection."""
        engine = AIRecommendationEngine()

        analysis = engine.analyze_creative(
            creative_id="test_1",
            creative_name="Winning Creative",
            metrics={
                'impressions': 10000,
                'clicks': 400,  # CTR = 4%
                'conversions': 60,  # CVR = 15%
                'spend': 200,
                'revenue': 1000  # ROAS = 5x
            }
        )

        assert analysis.verdict in ['winning', 'average']  # High CTR and CVR
        assert analysis.performance_score > 50
        assert analysis.ctr == 4.0

    def test_performance_score_losing(self):
        """Test losing creative detection."""
        engine = AIRecommendationEngine()

        analysis = engine.analyze_creative(
            creative_id="test_2",
            creative_name="Losing Creative",
            metrics={
                'impressions': 10000,
                'clicks': 20,  # CTR = 0.2%
                'conversions': 1,
                'spend': 100,
                'revenue': 20  # ROAS = 0.2x
            }
        )

        assert analysis.verdict == 'losing'
        assert analysis.performance_score < 30

    def test_audience_saturation(self):
        """Test audience saturation detection."""
        engine = AIRecommendationEngine()

        analysis = engine.detect_audience_saturation(
            audience_id="aud_1",
            audience_name="Test Audience",
            metrics={
                'impressions': 40000,
                'reach': 5000,  # High impression ratio
                'frequency': 8,  # High frequency
                'ctr': 0.5,
                'recent_ctr': 0.3,
                'historical_ctr': 1.0
            }
        )

        assert analysis.is_saturated is True
        assert analysis.saturation_level > 0.5
        assert len(analysis.recommendations) > 0

    def test_frequency_analysis(self):
        """Test frequency problem detection."""
        engine = AIRecommendationEngine()

        analysis = engine.analyze_frequency(
            campaign_id="camp_1",
            metrics={
                'frequency': 6,
                'impressions': 30000,
                'reach': 5000,
                'clicks': 150,
                'conversions': 5,
                'ctr_trend': 'decreasing'
            }
        )

        assert analysis.is_frequency_problem is True
        assert analysis.average_frequency == 6.0
        assert len(analysis.fatigue_signals) > 0

    def test_budget_recommendations(self):
        """Test budget recommendation generation."""
        engine = AIRecommendationEngine()

        campaigns = [
            {
                'id': 'camp_1',
                'name': 'High Performer',
                'spend': 100,
                'budget': 100,
                'roas': 4.0,  # 2x target
                'target_roas': 2.0,
                'conversions': 20,
                'impressions': 10000
            },
            {
                'id': 'camp_2',
                'name': 'Low Performer',
                'spend': 200,
                'budget': 200,
                'roas': 0.5,  # 0.25x target
                'target_roas': 2.0,
                'conversions': 2,
                'impressions': 5000
            }
        ]

        recommendations = engine.recommend_budget_actions(campaigns)

        assert len(recommendations) == 2

        # High performer should get increase
        high_rec = next(r for r in recommendations if r.campaign_id == 'camp_1')
        assert high_rec.action == 'increase'

        # Low performer should get decrease
        low_rec = next(r for r in recommendations if r.campaign_id == 'camp_2')
        assert low_rec.action == 'decrease'

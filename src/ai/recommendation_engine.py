"""
AI Recommendation Engine for MetaAdsAI
Detects winning/losing creatives, audience saturation, frequency problems.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils.logging_system import get_ai_logger

logger = get_ai_logger()


@dataclass
class CreativeAnalysis:
    """Analysis result for a creative."""
    creative_id: str
    creative_name: str
    performance_score: float  # 0-100
    verdict: str  # 'winning', 'losing', 'average'
    ctr: float
    conversion_rate: float
    cpa: float
    roas: float
    spend: float
    impressions: int
    recommendations: List[str]
    confidence: float  # 0-1


@dataclass
class AudienceSaturationAnalysis:
    """Audience saturation analysis."""
    audience_id: str
    audience_name: str
    saturation_level: float  # 0-1
    is_saturated: bool
    frequency_trend: str  # 'increasing', 'stable', 'decreasing'
    conversion_trend: str  # 'increasing', 'stable', 'decreasing'
    recommendations: List[str]
    expansion_suggestions: List[str]


@dataclass
class FrequencyAnalysis:
    """Frequency problem analysis."""
    campaign_id: str
    average_frequency: float
    optimal_frequency: float
    frequency_cap_suggestion: float
    is_frequency_problem: bool
    fatigue_signals: List[str]
    recommendations: List[str]


@dataclass
class BudgetRecommendation:
    """Budget action recommendation."""
    campaign_id: str
    campaign_name: str
    current_budget: float
    action: str  # 'increase', 'decrease', 'maintain', 'pause'
    recommended_budget: float
    percentage_change: float
    priority: str  # 'high', 'medium', 'low'
    reason: str
    confidence: float


@dataclass
class OptimizationReport:
    """Comprehensive optimization report."""
    generated_at: str
    period_start: str
    period_end: str
    campaigns_analyzed: int
    creative_analyses: List[CreativeAnalysis]
    saturation_analyses: List[AudienceSaturationAnalysis]
    frequency_analyses: List[FrequencyAnalysis]
    budget_recommendations: List[BudgetRecommendation]
    summary: Dict[str, Any]


class AIRecommendationEngine:
    """AI-powered recommendation engine for ad optimization."""

    # Performance thresholds
    WINNING_CTR_THRESHOLD = 2.5
    WINNING_CONVERSION_THRESHOLD = 5.0
    WINNING_CPA_THRESHOLD = 15.0
    WINNING_ROAS_THRESHOLD = 2.0

    LOSING_CTR_THRESHOLD = 0.5
    LOSING_CONVERSION_THRESHOLD = 1.0
    LOSING_CPA_THRESHOLD = 50.0
    LOSING_ROAS_THRESHOLD = 0.5

    SATURATION_FREQUENCY_THRESHOLD = 5.0
    SATURATION_IMPRESSION_RATIO_THRESHOLD = 8.0

    # Budget adjustment thresholds
    BUDGET_INCREASE_THRESHOLD = 1.2  # ROAS must be 20% above target
    BUDGET_DECREASE_THRESHOLD = 0.7  # ROAS below 70% of target
    MAX_BUDGET_INCREASE = 50.0  # Max 50% increase per recommendation
    MAX_BUDGET_DECREASE = 30.0  # Max 30% decrease per recommendation

    def __init__(self, data_dir: str = "./data/ai"):
        self.data_dir = Path(data_dir)
        self.insights_file = self.data_dir / "insights.json"
        self.recommendations_file = self.data_dir / "recommendations.json"
        self._ensure_dir()

    def _ensure_dir(self):
        """Ensure data directory exists."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def analyze_creative(
        self,
        creative_id: str,
        creative_name: str,
        metrics: Dict[str, float]
    ) -> CreativeAnalysis:
        """
        Analyze a creative's performance and determine if it's winning or losing.

        Args:
            creative_id: Unique identifier for the creative
            creative_name: Display name for the creative
            metrics: Dictionary with keys: impressions, clicks, conversions, spend, revenue
        """
        impressions = metrics.get('impressions', 0)
        clicks = metrics.get('clicks', 0)
        conversions = metrics.get('conversions', 0)
        spend = metrics.get('spend', 0)
        revenue = metrics.get('revenue', 0)

        # Calculate derived metrics
        ctr = (clicks / impressions * 100) if impressions > 0 else 0
        conversion_rate = (conversions / clicks * 100) if clicks > 0 else 0
        cpa = (spend / conversions) if conversions > 0 else float('inf')
        roas = (revenue / spend) if spend > 0 else 0

        # Calculate performance score (0-100)
        score = self._calculate_performance_score(ctr, conversion_rate, cpa, roas)

        # Determine verdict
        verdict, recommendations, confidence = self._determine_verdict(
            ctr, conversion_rate, cpa, roas, score, impressions
        )

        return CreativeAnalysis(
            creative_id=creative_id,
            creative_name=creative_name,
            performance_score=score,
            verdict=verdict,
            ctr=round(ctr, 2),
            conversion_rate=round(conversion_rate, 2),
            cpa=round(cpa, 2) if cpa != float('inf') else 0,
            roas=round(roas, 2),
            spend=round(spend, 2),
            impressions=int(impressions),
            recommendations=recommendations,
            confidence=confidence
        )

    def _calculate_performance_score(
        self,
        ctr: float,
        conversion_rate: float,
        cpa: float,
        roas: float
    ) -> float:
        """Calculate overall performance score."""
        score = 0.0
        max_score = 100.0

        # CTR component (max 30 points)
        if ctr >= 3.0:
            score += 30
        elif ctr >= 2.0:
            score += 20
        elif ctr >= 1.0:
            score += 10
        elif ctr >= 0.5:
            score += 5

        # Conversion rate component (max 30 points)
        if conversion_rate >= 10:
            score += 30
        elif conversion_rate >= 5:
            score += 20
        elif conversion_rate >= 2:
            score += 10
        elif conversion_rate >= 1:
            score += 5

        # CPA component (max 20 points) - inverse scoring
        if cpa <= 5:
            score += 20
        elif cpa <= 10:
            score += 15
        elif cpa <= 20:
            score += 10
        elif cpa <= 30:
            score += 5

        # ROAS component (max 20 points)
        if roas >= 4:
            score += 20
        elif roas >= 3:
            score += 15
        elif roas >= 2:
            score += 10
        elif roas >= 1:
            score += 5

        return min(score, max_score)

    def _determine_verdict(
        self,
        ctr: float,
        conversion_rate: float,
        cpa: float,
        roas: float,
        score: float,
        impressions: int
    ) -> tuple:
        """Determine creative verdict based on metrics."""
        recommendations = []
        confidence = 0.7  # Base confidence

        # Need minimum impressions for reliable analysis
        if impressions < 1000:
            return 'average', ['Need more data for reliable analysis'], 0.3

        winning_signals = 0
        losing_signals = 0

        # Check CTR
        if ctr >= self.WINNING_CTR_THRESHOLD:
            winning_signals += 1
        elif ctr <= self.LOSING_CTR_THRESHOLD:
            losing_signals += 1

        # Check conversion rate
        if conversion_rate >= self.WINNING_CONVERSION_THRESHOLD:
            winning_signals += 1
        elif conversion_rate <= self.LOSING_CONVERSION_THRESHOLD:
            losing_signals += 1

        # Check CPA
        if cpa <= self.WINNING_CPA_THRESHOLD and cpa > 0:
            winning_signals += 1
        elif cpa >= self.LOSING_CPA_THRESHOLD:
            losing_signals += 1

        # Check ROAS
        if roas >= self.WINNING_ROAS_THRESHOLD:
            winning_signals += 1
        elif roas <= self.LOSING_ROAS_THRESHOLD:
            losing_signals += 1

        # Adjust confidence based on signal strength
        confidence = min(0.9, 0.5 + (abs(winning_signals - losing_signals) * 0.1))

        if winning_signals >= 3 and winning_signals > losing_signals:
            verdict = 'winning'
            recommendations = [
                "🎉 This creative is performing well - consider scaling",
                "Create variations of this winning creative to test",
                "Increase budget allocation gradually"
            ]
        elif losing_signals >= 3 and losing_signals > winning_signals:
            verdict = 'losing'
            recommendations = [
                "⚠️ This creative is underperforming",
                "Review creative elements (copy, images, CTAs)",
                "Consider pausing and testing new approaches",
                "Analyze what winning creatives have in common"
            ]
        else:
            verdict = 'average'
            recommendations = [
                "📊 This creative is performing at average levels",
                "Monitor for changes in performance",
                "Consider testing against stronger performers"
            ]

        return verdict, recommendations, confidence

    def detect_audience_saturation(
        self,
        audience_id: str,
        audience_name: str,
        metrics: Dict[str, Any]
    ) -> AudienceSaturationAnalysis:
        """
        Detect if an audience is becoming saturated.

        Args:
            audience_id: Unique identifier for the audience
            audience_name: Display name
            metrics: Historical metrics over time
        """
        impressions = metrics.get('impressions', 0)
        reach = metrics.get('reach', 1)
        frequency = metrics.get('frequency', 1)
        conversions = metrics.get('conversions', 0)
        ctr = metrics.get('ctr', 0)

        # Calculate saturation metrics
        impression_ratio = impressions / reach if reach > 0 else 0

        # Detect trends (comparing recent vs historical)
        recent_ctr = metrics.get('recent_ctr', ctr)
        historical_ctr = metrics.get('historical_ctr', ctr)

        ctr_trend = 'stable'
        if recent_ctr < historical_ctr * 0.8:
            ctr_trend = 'decreasing'
        elif recent_ctr > historical_ctr * 1.1:
            ctr_trend = 'increasing'

        recent_frequency = metrics.get('recent_frequency', frequency)
        frequency_trend = 'increasing' if recent_frequency > frequency * 1.2 else 'stable'

        # Calculate saturation level (0-1)
        saturation = 0.0

        if frequency > self.SATURATION_FREQUENCY_THRESHOLD:
            saturation += 0.4
        elif frequency > 3:
            saturation += 0.2

        if impression_ratio > self.SATURATION_IMPRESSION_RATIO_THRESHOLD:
            saturation += 0.3
        elif impression_ratio > 5:
            saturation += 0.15

        if ctr_trend == 'decreasing':
            saturation += 0.3

        is_saturated = saturation >= 0.6

        recommendations = []
        expansion_suggestions = []

        if is_saturated:
            recommendations = [
                "🚨 Audience saturation detected",
                "Frequency is high - consider reducing frequency cap",
                "CTR is declining - creative refresh needed",
                "Expand to new audience segments"
            ]
            expansion_suggestions = [
                "Create lookalike audiences from best converters",
                "Target similar interests/behaviors",
                "Expand geographic targeting",
                "Try new creative messaging"
            ]
        else:
            recommendations = [
                "✅ Audience health looks good",
                "Continue monitoring frequency",
                "Watch for early saturation signals"
            ]

        return AudienceSaturationAnalysis(
            audience_id=audience_id,
            audience_name=audience_name,
            saturation_level=round(saturation, 2),
            is_saturated=is_saturated,
            frequency_trend=frequency_trend,
            conversion_trend=ctr_trend,
            recommendations=recommendations,
            expansion_suggestions=expansion_suggestions
        )

    def analyze_frequency(
        self,
        campaign_id: str,
        metrics: Dict[str, float]
    ) -> FrequencyAnalysis:
        """
        Analyze frequency issues and provide recommendations.

        Args:
            campaign_id: Campaign identifier
            metrics: Frequency metrics
        """
        frequency = metrics.get('frequency', 1)
        impressions = metrics.get('impressions', 0)
        reach = metrics.get('reach', 1)
        clicks = metrics.get('clicks', 0)
        conversions = metrics.get('conversions', 0)

        # Calculate actual frequency
        actual_frequency = impressions / reach if reach > 0 else 1

        # Determine optimal frequency (typically 2-3 for most audiences)
        optimal_frequency = 2.5

        # Frequency cap suggestion
        frequency_cap = min(actual_frequency * 1.2, 6.0)

        # Check for fatigue signals
        fatigue_signals = []
        if actual_frequency > 4:
            fatigue_signals.append("⚠️ Frequency exceeds 4 - high fatigue risk")
        if actual_frequency > 6:
            fatigue_signals.append("🚨 Frequency exceeds 6 - severe fatigue")
        if metrics.get('ctr_trend') == 'decreasing':
            fatigue_signals.append("📉 CTR declining - audience fatigue indicator")
        if metrics.get('conversion_trend') == 'decreasing':
            fatigue_signals.append("📉 Conversion rate declining")

        is_frequency_problem = actual_frequency > 4 or len(fatigue_signals) >= 2

        recommendations = []
        if is_frequency_problem:
            recommendations = [
                f"🎯 Set frequency cap at {frequency_cap:.1f}",
                "Use sequential messaging instead of same ad",
                "Create multiple ad variations for rotation",
                "Consider expanding audience targeting",
                "Reduce budget to allow frequency to decrease"
            ]
        else:
            recommendations = [
                f"📊 Frequency at {actual_frequency:.1f} - healthy range",
                "Monitor for changes",
                "Consider creative refresh every 2-3 weeks"
            ]

        return FrequencyAnalysis(
            campaign_id=campaign_id,
            average_frequency=round(actual_frequency, 2),
            optimal_frequency=optimal_frequency,
            frequency_cap_suggestion=round(frequency_cap, 1),
            is_frequency_problem=is_frequency_problem,
            fatigue_signals=fatigue_signals,
            recommendations=recommendations
        )

    def recommend_budget_actions(
        self,
        campaigns: List[Dict[str, Any]]
    ) -> List[BudgetRecommendation]:
        """
        Generate budget recommendations for campaigns.

        Args:
            campaigns: List of campaign data with metrics
        """
        recommendations = []

        for campaign in campaigns:
            campaign_id = campaign.get('id', '')
            campaign_name = campaign.get('name', 'Unnamed Campaign')
            spend = campaign.get('spend', 0)
            budget = campaign.get('budget', spend)
            roas = campaign.get('roas', 0)
            target_roas = campaign.get('target_roas', 2.0)
            conversions = campaign.get('conversions', 0)
            impressions = campaign.get('impressions', 0)

            # Skip if not enough data
            if spend < 10 or impressions < 100:
                continue

            # Calculate metrics
            roas_ratio = roas / target_roas if target_roas > 0 else 0

            # Determine action
            if conversions == 0 and spend > 20:
                # No conversions despite spend
                action = 'pause'
                recommended_budget = 0
                percentage_change = -100
                priority = 'high'
                reason = "No conversions recorded - investigate or pause"
            elif roas_ratio >= self.BUDGET_INCREASE_THRESHOLD:
                # ROAS exceeds target - increase budget
                action = 'increase'
                # Calculate recommended increase
                increase_pct = min((roas_ratio - 1) * 30, self.MAX_BUDGET_INCREASE)
                recommended_budget = budget * (1 + increase_pct / 100)
                percentage_change = increase_pct
                priority = 'high' if increase_pct >= 30 else 'medium'
                reason = f"ROAS {roas:.2f}x exceeds target {target_roas:.2f}x"
            elif roas_ratio >= 0.9:
                # Near target - maintain
                action = 'maintain'
                recommended_budget = budget
                percentage_change = 0
                priority = 'low'
                reason = f"ROAS {roas:.2f}x is meeting target"
            elif roas_ratio >= self.BUDGET_DECREASE_THRESHOLD:
                # Below target but not critical
                action = 'decrease'
                decrease_pct = min((1 - roas_ratio) * 50, self.MAX_BUDGET_DECREASE)
                recommended_budget = budget * (1 - decrease_pct / 100)
                percentage_change = -decrease_pct
                priority = 'medium'
                reason = f"ROAS {roas:.2f}x below target {target_roas:.2f}x"
            else:
                # Significantly below target
                action = 'decrease'
                decrease_pct = self.MAX_BUDGET_DECREASE
                recommended_budget = budget * (1 - decrease_pct / 100)
                percentage_change = -decrease_pct
                priority = 'high'
                reason = f"ROAS {roas:.2f}x significantly below target {target_roas:.2f}x"

            recommendations.append(BudgetRecommendation(
                campaign_id=campaign_id,
                campaign_name=campaign_name,
                current_budget=round(budget, 2),
                action=action,
                recommended_budget=round(recommended_budget, 2),
                percentage_change=round(percentage_change, 1),
                priority=priority,
                reason=reason,
                confidence=0.75 if spend > 100 else 0.5
            ))

        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: (priority_order[x.priority], -x.percentage_change))

        return recommendations

    def generate_optimization_report(
        self,
        campaigns: List[Dict[str, Any]],
        period_start: Optional[str] = None,
        period_end: Optional[str] = None
    ) -> OptimizationReport:
        """
        Generate comprehensive optimization report.

        Args:
            campaigns: List of campaign data with nested creative and audience data
            period_start: Start of analysis period
            period_end: End of analysis period
        """
        if period_start is None:
            period_start = datetime.now().strftime('%Y-%m-%d')
        if period_end is None:
            period_end = datetime.now().strftime('%Y-%m-%d')

        creative_analyses = []
        saturation_analyses = []
        frequency_analyses = []
        budget_recommendations = []

        for campaign in campaigns:
            campaign_id = campaign.get('id', '')
            campaign_name = campaign.get('name', '')

            # Analyze creatives
            for creative in campaign.get('creatives', []):
                analysis = self.analyze_creative(
                    creative.get('id', ''),
                    creative.get('name', ''),
                    creative.get('metrics', {})
                )
                creative_analyses.append(analysis)

            # Analyze audiences
            for audience in campaign.get('audiences', []):
                saturation = self.detect_audience_saturation(
                    audience.get('id', ''),
                    audience.get('name', ''),
                    audience.get('metrics', {})
                )
                saturation_analyses.append(saturation)

            # Analyze frequency
            frequency = self.analyze_frequency(
                campaign_id,
                campaign.get('frequency_metrics', {})
            )
            frequency_analyses.append(frequency)

        # Budget recommendations
        budget_recommendations = self.recommend_budget_actions(campaigns)

        # Generate summary
        summary = {
            'total_campaigns': len(campaigns),
            'total_creatives': len(creative_analyses),
            'winning_creatives': len([c for c in creative_analyses if c.verdict == 'winning']),
            'losing_creatives': len([c for c in creative_analyses if c.verdict == 'losing']),
            'average_creatives': len([c for c in creative_analyses if c.verdict == 'average']),
            'saturated_audiences': len([a for a in saturation_analyses if a.is_saturated]),
            'frequency_issues': len([f for f in frequency_analyses if f.is_frequency_problem]),
            'budget_increases': len([r for r in budget_recommendations if r.action == 'increase']),
            'budget_decreases': len([r for r in budget_recommendations if r.action == 'decrease']),
            'pauses_recommended': len([r for r in budget_recommendations if r.action == 'pause'])
        }

        report = OptimizationReport(
            generated_at=datetime.now().isoformat(),
            period_start=period_start,
            period_end=period_end,
            campaigns_analyzed=len(campaigns),
            creative_analyses=creative_analyses,
            saturation_analyses=saturation_analyses,
            frequency_analyses=frequency_analyses,
            budget_recommendations=budget_recommendations,
            summary=summary
        )

        # Save report
        self._save_report(report)

        return report

    def _save_report(self, report: OptimizationReport):
        """Save report to file."""
        data = {
            'generated_at': report.generated_at,
            'period_start': report.period_start,
            'period_end': report.period_end,
            'campaigns_analyzed': report.campaigns_analyzed,
            'summary': report.summary,
            'budget_recommendations': [
                {
                    **r.__dict__,
                    'recommended_budget': r.recommended_budget
                }
                for r in report.budget_recommendations
            ]
        }

        with open(self.recommendations_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_latest_recommendations(self) -> Optional[Dict]:
        """Get the latest saved recommendations."""
        if self.recommendations_file.exists():
            with open(self.recommendations_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None


# Singleton
_ai_engine_instance: Optional[AIRecommendationEngine] = None


def get_ai_engine() -> AIRecommendationEngine:
    """Get or create AI engine singleton."""
    global _ai_engine_instance
    if _ai_engine_instance is None:
        _ai_engine_instance = AIRecommendationEngine()
    return _ai_engine_instance

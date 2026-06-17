"""
AI Module for MetaAdsAI - Phase 5 Complete.
"""

from src.ai.recommendation_engine import (
    AIRecommendationEngine,
    CreativeAnalysis,
    AudienceSaturationAnalysis,
    FrequencyAnalysis,
    BudgetRecommendation,
    OptimizationReport,
    get_ai_engine
)
from src.ai.api import ai_bp

__all__ = [
    'AIRecommendationEngine',
    'CreativeAnalysis',
    'AudienceSaturationAnalysis',
    'FrequencyAnalysis',
    'BudgetRecommendation',
    'OptimizationReport',
    'get_ai_engine',
    'ai_bp',
]

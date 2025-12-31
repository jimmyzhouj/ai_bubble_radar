"""
Pydantic data models for AI Bubble Radar.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ArticleAnalysis(BaseModel):
    """Analysis result for a single article."""
    url: str
    title: str = ""
    relevance_score: int = Field(default=0, ge=0, le=100, description="0-100 relevance to bubble indicators")
    indicator_category: str = "other"  # Which indicator this article relates to
    indicator_score: int = Field(default=0, ge=0, le=100, description="0-100 risk score for indicator")
    risk_signals: list[str] = Field(default_factory=list, description="Detected risk signals")
    summary: str = ""
    source_weight: float = 1.0  # Source credibility weight
    is_new: bool = True  # False if skipped (already in storage)


class ScanResult(BaseModel):
    """Complete scan result returned by /run-scan endpoint."""
    bubble_probability: int = Field(default=0, ge=0, le=100, description="0-100 probability score")
    risk_level: str = ""  # e.g., "noise", "rising", "high", "burst"
    interpretation: str = ""
    indicator_scores: dict = Field(default_factory=dict)  # Score per indicator
    analyses: list[ArticleAnalysis] = Field(default_factory=list)
    keywords_used: list[str] = Field(default_factory=list)
    articles_analyzed: int = 0
    articles_skipped: int = 0  # Already in storage
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class StoredArticle(BaseModel):
    """Article record stored in SQLite."""
    url: str
    content: str = ""  # Article summary
    news_date: Optional[str] = None
    store_date: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    # Enhanced storage fields
    title: str = ""  # Article title
    relevance_score: int = Field(default=0, ge=0, le=100)  # Relevance score (0-100)
    risk_signals: list[str] = Field(default_factory=list)  # Detected risk signals
    indicator_category: Optional[str] = None  # Which indicator: openai_revenue, openai_users, nvidia_earnings, capex_cuts, other

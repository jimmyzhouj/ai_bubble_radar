"""
LLM client for AI Bubble Radar.
Handles keyword generation, article analysis, and probability calculation.
"""
import json
import os
import re
import time
from openai import OpenAI

from logging_config import get_logger

logger = get_logger("llm_client")

# Retry configuration
MAX_RETRIES = 3
RETRY_DELAY_BASE = 1  # seconds


def extract_json(text: str) -> any:
    """Extract JSON from text that may contain thinking/reasoning before the JSON."""
    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Remove markdown code blocks if present
    if "```" in text:
        # Find content between ```json and ``` or just ``` and ```
        match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass
    
    # Try to find JSON array [...] or object {...}
    # Look for array first (for keywords)
    array_match = re.search(r'\[[\s\S]*?\]', text)
    if array_match:
        try:
            return json.loads(array_match.group())
        except json.JSONDecodeError:
            pass
    
    # Look for object
    obj_match = re.search(r'\{[\s\S]*\}', text)
    if obj_match:
        try:
            return json.loads(obj_match.group())
        except json.JSONDecodeError:
            pass
    
    raise ValueError(f"Could not extract JSON from response")


def is_retryable_error(error: Exception) -> bool:
    """Check if an error is retryable (503, overloaded, etc.)."""
    error_str = str(error).lower()
    return any(keyword in error_str for keyword in ["503", "overload", "unavailable", "rate limit", "429"])


class LLMClient:
    """Client for LLM interactions using OpenAI SDK with custom base URL."""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("SUPER_MIND_API_KEY"),
            base_url="https://space.ai-builders.com/backend/v1"
        )
        self.model = "supermind-agent-v1"
        logger.info(f"LLMClient initialized with model: {self.model}")
    
    def generate_keywords(self, background_context: str) -> list[str]:
        """Generate search keywords based on strategic context."""
        logger.debug("Generating search keywords from background context")
        
        prompt = f"""Based on the following strategic monitoring context, generate 5-8 search keywords 
or phrases that would help find relevant news articles about AI bubble signals.

Context:
{background_context}

Return ONLY a JSON array of strings, e.g.: ["keyword1", "keyword2", ...]
Do not include any explanation, just the JSON array."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            content = response.choices[0].message.content.strip()
            logger.debug(f"Raw keyword response: {content[:500]}...")
            
            # Extract JSON from response (handles thinking text)
            keywords = extract_json(content)
            if isinstance(keywords, list):
                logger.info(f"Generated {len(keywords)} keywords: {keywords}")
                return keywords
        except Exception as e:
            logger.error(f"Failed to generate keywords: {e}")
        
        # Fallback keywords
        fallback = ["OpenAI revenue", "AI bubble", "Nvidia earnings", "AI investment slowdown"]
        logger.warning(f"Using fallback keywords: {fallback}")
        return fallback
    
    def analyze_article(self, url: str, background_context: str) -> dict:
        """Analyze an article URL for bubble signals. LLM can read URLs directly."""
        logger.debug(f"Analyzing article: {url}")
        
        prompt = f"""Analyze the following article URL for AI bubble burst signals.
The LLM can read the URL content directly.

Article URL: {url}

Strategic Context:
{background_context}

Analyze this article and return a JSON object with:
{{
    "title": "article title",
    "indicator_category": one of ["openai_revenue", "openai_users", "openai_active", "capex_cuts", "nvidia_earnings", "other"],
    "indicator_score": 0-100 (how strongly this article signals risk for its indicator category),
    "risk_signals": ["signal1", "signal2", ...],
    "summary": "brief summary of key points related to AI bubble"
}}

Indicator categories:
- openai_revenue: OpenAI revenue, earnings, profit, funding, cash burn
- openai_users: OpenAI/ChatGPT paying users, subscribers
- openai_active: OpenAI/ChatGPT active users, MAU decline
- capex_cuts: Big Tech data center investment cuts (Meta, Microsoft, Google, Amazon)
- nvidia_earnings: Nvidia earnings, GPU demand, data center revenue
- other: General AI market/bubble signals not fitting above categories

Return ONLY the JSON object, no explanation."""

        max_retries = 2
        last_error = None
        
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3
                )
                content = response.choices[0].message.content.strip()
                logger.debug(f"Raw analysis response (attempt {attempt + 1}): {content[:500]}...")
                
                # Extract JSON from response (handles thinking text)
                result = extract_json(content)
                
                # Ensure backward compatibility: map indicator_score to relevance_score
                if "indicator_score" in result and "relevance_score" not in result:
                    result["relevance_score"] = result["indicator_score"]
                
                logger.info(f"Article analyzed: {result.get('title', 'Unknown')[:50]}... | Indicator: {result.get('indicator_category', 'unknown')} | Score: {result.get('indicator_score', 0)}")
                return result
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    logger.warning(f"Retry {attempt + 1}/{max_retries} for {url[:50]}... - Error: {e}")
                    time.sleep(1)  # Brief pause before retry
                    continue
                else:
                    logger.error(f"Failed to analyze article after {max_retries} attempts: {url}")
        
        # Return failure with special flag (don't store this)
        return {
            "title": "Analysis failed",
            "indicator_category": "other",
            "indicator_score": 0,
            "relevance_score": 0,
            "risk_signals": [],
            "summary": f"Failed to analyze: {str(last_error)}",
            "analysis_failed": True  # Flag to prevent storing
        }
    
    def calculate_probability(self, analyses: list[dict], background_context: str) -> dict:
        """Calculate bubble burst probability using indicator-based weighted scoring."""
        from source_config import INDICATOR_WEIGHTS
        
        logger.debug(f"Calculating probability from {len(analyses)} analyses")
        
        # Group analyses by indicator and calculate weighted averages
        indicator_data = {}  # indicator -> {total_score, total_weight}
        for a in analyses:
            indicator = a.get("indicator_category", "other")
            score = a.get("indicator_score", a.get("relevance_score", 0))
            source_weight = a.get("source_weight", 1.0)  # Default to 1.0 if not set
            
            if indicator not in indicator_data:
                indicator_data[indicator] = {"total_score": 0, "total_weight": 0}
            
            indicator_data[indicator]["total_score"] += score * source_weight
            indicator_data[indicator]["total_weight"] += source_weight
        
        # Calculate weighted average per indicator
        indicator_scores = {}
        for indicator, data in indicator_data.items():
            if data["total_weight"] > 0:
                indicator_scores[indicator] = data["total_score"] / data["total_weight"]
            else:
                indicator_scores[indicator] = 0
        
        logger.info(f"Indicator scores: {indicator_scores}")
        
        # Calculate final probability using indicator weights
        final_probability = 0
        for indicator, weight in INDICATOR_WEIGHTS.items():
            score = indicator_scores.get(indicator, 0)
            final_probability += score * weight
        
        final_probability = int(round(final_probability))
        
        # Determine risk level
        if final_probability >= 80:
            risk_level = "burst"
        elif final_probability >= 60:
            risk_level = "high"
        elif final_probability >= 30:
            risk_level = "rising"
        else:
            risk_level = "noise"
        
        # Generate interpretation
        top_indicators = sorted(
            [(k, v) for k, v in indicator_scores.items() if v > 0],
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        if top_indicators:
            interpretation = f"Top signals: " + ", ".join(
                [f"{ind} ({int(score)}%)" for ind, score in top_indicators]
            )
        else:
            interpretation = "No significant signals detected."
        
        result = {
            "bubble_probability": final_probability,
            "risk_level": risk_level,
            "interpretation": interpretation,
            "indicator_scores": indicator_scores
        }
        
        logger.info(f"Probability calculated: {final_probability}% - {risk_level}")
        return result

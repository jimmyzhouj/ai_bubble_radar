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
    "relevance_score": 0-100 (how relevant to bubble indicators),
    "risk_signals": ["signal1", "signal2", ...],
    "summary": "brief summary of key points related to AI bubble"
}}

Return ONLY the JSON object, no explanation."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            content = response.choices[0].message.content.strip()
            logger.debug(f"Raw analysis response: {content[:500]}...")
            
            # Extract JSON from response (handles thinking text)
            result = extract_json(content)
            logger.info(f"Article analyzed: {result.get('title', 'Unknown')[:50]}... | Relevance: {result.get('relevance_score', 0)}")
            return result
        except Exception as e:
            logger.error(f"Failed to analyze article {url}: {e}")
            return {
                "title": "Analysis failed",
                "relevance_score": 0,
                "risk_signals": [],
                "summary": f"Failed to analyze: {str(e)}"
            }
    
    def calculate_probability(self, analyses: list[dict], background_context: str) -> dict:
        """Calculate bubble burst probability from all analyses."""
        logger.debug(f"Calculating probability from {len(analyses)} analyses")
        
        analyses_summary = json.dumps(analyses, indent=2)
        
        prompt = f"""Based on the following article analyses and the scoring model in the context,
calculate the AI bubble burst probability.

Strategic Context (includes scoring model):
{background_context}

Article Analyses:
{analyses_summary}

Calculate the probability using the weighted scoring model from the context.
Return a JSON object:
{{
    "bubble_probability": 0-100,
    "risk_level": "noise" | "rising" | "high" | "burst",
    "interpretation": "brief explanation of the score"
}}

Risk level mapping:
- 0-30: "noise"
- 30-60: "rising" 
- 60-80: "high"
- 80-100: "burst"

Return ONLY the JSON object."""

        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2
                )
                content = response.choices[0].message.content.strip()
                logger.debug(f"Raw probability response: {content[:500]}...")
                
                # Extract JSON from response (handles thinking text)
                result = extract_json(content)
                logger.info(f"Probability calculated: {result.get('bubble_probability', 0)}% - {result.get('risk_level', 'unknown')}")
                return result
            except Exception as e:
                last_error = e
                if is_retryable_error(e) and attempt < MAX_RETRIES - 1:
                    delay = RETRY_DELAY_BASE * (2 ** attempt)
                    logger.warning(f"Retryable error on attempt {attempt + 1}/{MAX_RETRIES}, waiting {delay}s: {e}")
                    time.sleep(delay)
                    continue
                else:
                    logger.error(f"Failed to calculate probability: {e}")
                    break
        
        return {
            "bubble_probability": 0,
            "risk_level": "noise",
            "interpretation": f"Failed to calculate (tried {MAX_RETRIES} times): {str(last_error)[:100]}"
        }


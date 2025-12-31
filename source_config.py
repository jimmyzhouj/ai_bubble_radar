"""
Configuration for trusted sources and indicator weights.
"""
from urllib.parse import urlparse

# Trusted source tiers (domain -> weight)
# Tier 1: 1.0, Tier 2: 0.7, Tier 3: 0.5
TRUSTED_SOURCES = {
    # Tier 1 (1.0) - Premier Financial/Tech News
    "reuters.com": 1.0,
    "ft.com": 1.0,
    "bloomberg.com": 1.0,
    "wsj.com": 1.0,
    "theinformation.com": 1.0,
    "nytimes.com": 1.0,
    # Tier 2 (0.7) - Quality Tech/Finance Media
    "techcrunch.com": 0.7,
    "arstechnica.com": 0.7,
    "theverge.com": 0.7,
    "wired.com": 0.7,
    "cnbc.com": 0.7,
    "yahoo.com": 0.7,  # finance.yahoo.com, sg.finance.yahoo.com, etc.
    "fool.com": 0.7,   # Motley Fool
    "businessinsider.com": 0.7,
    "fortune.com": 0.7,
    "forbes.com": 0.7,
    "geekwire.com": 0.7,
    "mashable.com": 0.7,
    "diginomica.com": 0.7,
    # Tier 3 (0.5) - Analysts, Research & Niche
    "stratechery.com": 0.5,
    "semianalysis.com": 0.5,
    "epochai.substack.com": 0.5,
    "futurism.com": 0.5,
    "goldmansachs.com": 0.5,
    "ubs.com": 0.5,
    "nvidia.com": 0.5,      # Official Nvidia news
    "nvidianews.nvidia.com": 0.5,
    "openai.com": 0.5,      # Official OpenAI
}

# Indicator weights (must sum to 1.0)
INDICATOR_WEIGHTS = {
    "openai_revenue": 0.30,
    "openai_users": 0.25,
    "openai_active": 0.15,
    "capex_cuts": 0.20,
    "nvidia_earnings": 0.10,
}

# Valid indicator categories
VALID_INDICATORS = list(INDICATOR_WEIGHTS.keys()) + ["other"]


def get_source_weight(url: str) -> float | None:
    """
    Get the source weight for a URL.
    Returns None if the source is not trusted (should be rejected).
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove 'www.' prefix if present
        if domain.startswith("www."):
            domain = domain[4:]
        
        # Check for exact match first
        if domain in TRUSTED_SOURCES:
            return TRUSTED_SOURCES[domain]
        
        # Check if domain ends with any trusted domain (for subdomains)
        for trusted_domain, weight in TRUSTED_SOURCES.items():
            if domain.endswith("." + trusted_domain) or domain == trusted_domain:
                return weight
        
        return None  # Untrusted source
    except Exception:
        return None


def is_trusted_source(url: str) -> bool:
    """Check if a URL is from a trusted source."""
    return get_source_weight(url) is not None

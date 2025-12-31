"""
Scanner orchestration for AI Bubble Radar.
Coordinates the two-stage scan workflow.
"""
from datetime import datetime
from pathlib import Path

from logging_config import get_logger, debug_step
from models import ArticleAnalysis, ScanResult, StoredArticle
from services.llm_client import LLMClient
from services.search_client import SearchClient
from services.storage import ArticleStorage

logger = get_logger("scanner")

# Maximum articles to analyze per scan (reduced for deeper analysis)
MAX_ARTICLES = 8

# Path to background context
BACKGROUND_PATH = Path(__file__).parent.parent / "doc" / "background.md"


class Scanner:
    """Orchestrates the two-stage scan workflow."""
    
    def __init__(self):
        self.llm_client = LLMClient()
        self.search_client = SearchClient()
        self.storage = ArticleStorage()
        logger.info("Scanner initialized")
    
    def _load_background(self) -> str:
        """Load strategic context from background.md."""
        try:
            content = BACKGROUND_PATH.read_text(encoding="utf-8")
            logger.debug(f"Loaded background context: {len(content)} chars")
            return content
        except Exception as e:
            logger.error(f"Failed to load background.md: {e}")
            return ""
    
    def _classify_indicator(self, analysis: ArticleAnalysis) -> str:
        """Classify article into indicator category based on content."""
        # Combine text for keyword matching
        text = f"{analysis.title} {analysis.summary} {' '.join(analysis.risk_signals)}".lower()
        
        # Define keyword patterns for each indicator
        indicators = {
            "openai_revenue": ["openai revenue", "openai earnings", "openai profit", "openai loss", 
                               "openai funding", "openai valuation", "openai cash burn", "openai financing"],
            "openai_users": ["openai users", "chatgpt users", "mau decline", "user decline", 
                            "subscriber", "paying users", "active users", "chatgpt growth"],
            "nvidia_earnings": ["nvidia", "nvda", "gpu demand", "data center revenue", 
                               "nvidia earnings", "nvidia guidance"],
            "capex_cuts": ["capex cut", "data center investment", "infrastructure spending", 
                          "capital expenditure", "meta capex", "microsoft capex", "google capex", 
                          "amazon capex", "hyperscaler"],
        }
        
        # Score each indicator
        scores = {}
        for indicator, keywords in indicators.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[indicator] = score
        
        # Return highest scoring indicator, or "other" if no match
        if scores:
            return max(scores, key=scores.get)
        return "other"
    
    async def run_scan(self) -> ScanResult:
        """Execute the complete two-stage scan workflow."""
        logger.info("=" * 60)
        logger.info("Starting scan workflow")
        logger.info("=" * 60)
        
        # Step 1: Load strategic context
        debug_step(logger, "LOAD BACKGROUND", f"Reading from {BACKGROUND_PATH}")
        background = self._load_background()
        if not background:
            logger.error("No background context available")
            return ScanResult(interpretation="Failed: No background context")
        logger.info(f"✓ Background loaded: {len(background)} characters")
        
        # Step 2: Generate keywords
        debug_step(logger, "GENERATE KEYWORDS", "Using LLM to generate search keywords")
        logger.info("STAGE 1: Keyword generation and search")
        keywords = self.llm_client.generate_keywords(background)
        logger.info(f"✓ Generated {len(keywords)} keywords: {keywords}")
        
        # Step 3: Search for articles
        debug_step(logger, "SEARCH ARTICLES", f"Searching with {len(keywords)} keywords")
        search_results = await self.search_client.search_multiple(keywords)
        logger.info(f"✓ Found {len(search_results)} unique articles from search")
        
        if not search_results:
            logger.warning("No search results found")
            return ScanResult(
                keywords_used=keywords,
                interpretation="No articles found matching the search criteria"
            )
        
        # Stage 2: Analyze each article (with deduplication)
        debug_step(logger, "ANALYZE ARTICLES", f"Processing until {MAX_ARTICLES} NEW articles analyzed")
        logger.info("STAGE 2: Article analysis with deduplication")
        analyses = []
        articles_skipped = 0
        articles_analyzed = 0
        
        for i, result in enumerate(search_results):
            # Stop when we've analyzed enough NEW articles
            if articles_analyzed >= MAX_ARTICLES:
                logger.info(f"Reached {MAX_ARTICLES} new articles, stopping scan")
                break
            
            url = result.get("url", "")
            if not url:
                continue
            
            article_num = f"[new:{articles_analyzed+1}/{MAX_ARTICLES}]"
            
            # Check if already analyzed
            if self.storage.url_exists(url):
                debug_step(logger, f"SKIP URL [{i+1}]", f"Already in storage: {url[:50]}...")
                logger.info(f"[{i+1}] SKIP (already stored): {url[:60]}...")
                articles_skipped += 1
                
                # Fetch stored article data for display
                stored_article = self.storage.get_article_by_url(url)
                if stored_article:
                    analyses.append(ArticleAnalysis(
                        url=url,
                        title=stored_article.title or result.get("title", "Previously analyzed"),
                        relevance_score=stored_article.relevance_score,
                        indicator_category=stored_article.indicator_category or "other",
                        indicator_score=stored_article.relevance_score,  # Use relevance_score as indicator_score
                        risk_signals=stored_article.risk_signals,
                        summary=stored_article.content,
                        is_new=False
                    ))
                else:
                    analyses.append(ArticleAnalysis(
                        url=url,
                        title=result.get("title", "Previously analyzed"),
                        is_new=False
                    ))
                continue
            
            # Analyze new article
            debug_step(logger, f"ANALYZE ARTICLE {article_num}", f"Sending to LLM: {url[:50]}...")
            logger.info(f"{article_num} Analyzing: {url[:60]}...")
            analysis_result = self.llm_client.analyze_article(url, background)
            
            # Skip storing if analysis failed
            if analysis_result.get("analysis_failed"):
                logger.warning(f"⚠ Skipping failed article (will retry next scan): {url[:60]}...")
                continue
            
            # Get source weight from search result
            source_weight = result.get("source_weight", 1.0)
            indicator_category = analysis_result.get("indicator_category", "other")
            
            analysis = ArticleAnalysis(
                url=url,
                title=analysis_result.get("title", ""),
                relevance_score=analysis_result.get("relevance_score", analysis_result.get("indicator_score", 0)),
                indicator_category=indicator_category,
                indicator_score=analysis_result.get("indicator_score", 0),
                risk_signals=analysis_result.get("risk_signals", []),
                summary=analysis_result.get("summary", ""),
                source_weight=source_weight,
                is_new=True
            )
            analyses.append(analysis)
            articles_analyzed += 1
            logger.info(f"✓ Analysis complete: indicator={indicator_category}, score={analysis.indicator_score}, weight={source_weight}")
            
            # Store the article with enhanced fields
            debug_step(logger, f"STORE ARTICLE {article_num}", f"Saving to SQLite")
            stored = StoredArticle(
                url=url,
                content=analysis.summary,
                news_date=result.get("date"),
                store_date=datetime.utcnow().isoformat(),
                title=analysis.title,
                relevance_score=analysis.relevance_score,
                risk_signals=analysis.risk_signals,
                indicator_category=indicator_category
            )
            self.storage.save_article(stored)
            logger.info(f"✓ Article stored in database (category: {indicator_category})")
        
        logger.info(f"Analysis complete: {articles_analyzed} analyzed, {articles_skipped} skipped")
        
        # Step 4: Calculate probability (include ALL analyses, both new and skipped)
        all_valid_analyses = [a for a in analyses if a.indicator_score > 0]
        
        if all_valid_analyses:
            debug_step(logger, "CALCULATE PROBABILITY", f"Synthesizing {len(all_valid_analyses)} analyses (new + historical)")
            logger.info(f"Calculating bubble probability from {len(all_valid_analyses)} articles")
            probability_result = self.llm_client.calculate_probability(
                [a.model_dump() for a in all_valid_analyses],
                background
            )
            logger.info(f"✓ Probability: {probability_result.get('bubble_probability', 0)}% ({probability_result.get('risk_level', 'unknown')})")
        else:
            debug_step(logger, "SKIP PROBABILITY", "No relevant analyses found")
            logger.info("No relevant analyses, using default probability")
            probability_result = {
                "bubble_probability": 0,
                "risk_level": "noise",
                "interpretation": "No new relevant articles to analyze"
            }
        
        # Build final result
        debug_step(logger, "BUILD RESULT", "Assembling scan result")
        result = ScanResult(
            bubble_probability=int(probability_result.get("bubble_probability", 0)),
            risk_level=probability_result.get("risk_level", "noise"),
            interpretation=probability_result.get("interpretation", ""),
            indicator_scores=probability_result.get("indicator_scores", {}),
            analyses=analyses,
            keywords_used=keywords,
            articles_analyzed=articles_analyzed,
            articles_skipped=articles_skipped,
            timestamp=datetime.utcnow().isoformat()
        )
        
        logger.info("=" * 60)
        logger.info(f"SCAN COMPLETE: {result.bubble_probability}% probability - {result.risk_level}")
        logger.info(f"  → Analyzed: {articles_analyzed} | Skipped: {articles_skipped}")
        logger.info("=" * 60)
        
        return result

    async def run_scan_stream(self):
        """Execute scan workflow as a generator, yielding SSE events."""
        import json
        
        def sse_event(event_type: str, data: dict) -> str:
            """Format data as SSE event."""
            return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
        
        logger.info("=" * 60)
        logger.info("Starting STREAMING scan workflow")
        logger.info("=" * 60)
        
        # Step 1: Load background
        yield sse_event("log", {"message": "Loading strategic context..."})
        background = self._load_background()
        if not background:
            yield sse_event("error", {"message": "Failed: No background context"})
            return
        
        # Step 2: Generate keywords
        yield sse_event("log", {"message": "Generating search keywords..."})
        keywords = self.llm_client.generate_keywords(background)
        yield sse_event("log", {"message": f"Generated {len(keywords)} keywords: {', '.join(keywords[:3])}..."})
        
        # Step 3: Search for articles
        yield sse_event("log", {"message": "Searching for articles..."})
        search_results = await self.search_client.search_multiple(keywords)
        yield sse_event("log", {"message": f"Found {len(search_results)} unique articles"})
        
        if not search_results:
            yield sse_event("result", {
                "bubble_probability": 0,
                "risk_level": "noise",
                "interpretation": "No articles found matching the search criteria",
                "articles_analyzed": 0,
                "articles_skipped": 0
            })
            return
        
        # Stage 2: Analyze articles
        analyses = []
        articles_skipped = 0
        articles_analyzed = 0
        
        for i, result in enumerate(search_results):
            if articles_analyzed >= MAX_ARTICLES:
                break
            
            url = result.get("url", "")
            if not url:
                continue
            
            # Check if already analyzed
            if self.storage.url_exists(url):
                articles_skipped += 1
                
                # Fetch stored article data for display
                stored_article = self.storage.get_article_by_url(url)
                if stored_article:
                    yield sse_event("skip", {
                        "url": url,
                        "title": stored_article.title or result.get("title", "Previously analyzed"),
                        "indicator_score": stored_article.relevance_score,
                        "indicator_category": stored_article.indicator_category or "other",
                        "risk_signals": stored_article.risk_signals,
                        "summary": stored_article.content,
                        "skipped_count": articles_skipped
                    })
                    analyses.append(ArticleAnalysis(
                        url=url,
                        title=stored_article.title or result.get("title", "Previously analyzed"),
                        relevance_score=stored_article.relevance_score,
                        indicator_category=stored_article.indicator_category or "other",
                        indicator_score=stored_article.relevance_score,
                        risk_signals=stored_article.risk_signals,
                        summary=stored_article.content,
                        is_new=False
                    ))
                else:
                    yield sse_event("skip", {
                        "url": url,
                        "title": result.get("title", "Previously analyzed"),
                        "skipped_count": articles_skipped
                    })
                    analyses.append(ArticleAnalysis(
                        url=url,
                        title=result.get("title", "Previously analyzed"),
                        is_new=False
                    ))
                continue
            
            # Analyze new article
            yield sse_event("log", {"message": f"Analyzing article {articles_analyzed + 1}/{MAX_ARTICLES}..."})
            analysis_result = self.llm_client.analyze_article(url, background)
            
            # Skip storing if analysis failed
            if analysis_result.get("analysis_failed"):
                yield sse_event("log", {"message": f"⚠ Analysis failed, will retry next scan"})
                continue
            
            # Get source weight from search result
            source_weight = result.get("source_weight", 1.0)
            indicator_category = analysis_result.get("indicator_category", "other")
            
            analysis = ArticleAnalysis(
                url=url,
                title=analysis_result.get("title", ""),
                relevance_score=analysis_result.get("relevance_score", analysis_result.get("indicator_score", 0)),
                indicator_category=indicator_category,
                indicator_score=analysis_result.get("indicator_score", 0),
                risk_signals=analysis_result.get("risk_signals", []),
                summary=analysis_result.get("summary", ""),
                source_weight=source_weight,
                is_new=True
            )
            analyses.append(analysis)
            articles_analyzed += 1
            
            # Store article
            stored = StoredArticle(
                url=url,
                content=analysis.summary,
                news_date=result.get("date"),
                store_date=datetime.utcnow().isoformat(),
                title=analysis.title,
                relevance_score=analysis.relevance_score,
                risk_signals=analysis.risk_signals,
                indicator_category=indicator_category
            )
            self.storage.save_article(stored)
            
            # Yield article event
            yield sse_event("article", {
                "url": url,
                "title": analysis.title,
                "indicator_score": analysis.indicator_score,
                "indicator_category": indicator_category,
                "source_weight": source_weight,
                "risk_signals": analysis.risk_signals,
                "summary": analysis.summary,
                "is_new": True,
                "analyzed_count": articles_analyzed,
                "max_articles": MAX_ARTICLES
            })
        
        # Step 4: Calculate probability (include ALL analyses, both new and skipped)
        all_valid_analyses = [a for a in analyses if a.indicator_score > 0]
        
        if all_valid_analyses:
            yield sse_event("log", {"message": f"Calculating probability from {len(all_valid_analyses)} articles..."})
            probability_result = self.llm_client.calculate_probability(
                [a.model_dump() for a in all_valid_analyses],
                background
            )
        else:
            probability_result = {
                "bubble_probability": 0,
                "risk_level": "noise",
                "interpretation": "No relevant articles to analyze",
                "indicator_scores": {}
            }
        
        # Final result
        yield sse_event("result", {
            "bubble_probability": int(probability_result.get("bubble_probability", 0)),
            "risk_level": probability_result.get("risk_level", "noise"),
            "interpretation": probability_result.get("interpretation", ""),
            "indicator_scores": probability_result.get("indicator_scores", {}),
            "articles_analyzed": articles_analyzed,
            "articles_skipped": articles_skipped,
            "keywords_used": keywords,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.info("=" * 60)
        logger.info(f"STREAMING SCAN COMPLETE: {probability_result.get('bubble_probability', 0)}%")
        logger.info("=" * 60)


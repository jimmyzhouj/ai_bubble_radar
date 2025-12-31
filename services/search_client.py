"""
Search API client for AI Bubble Radar.
"""
import os
import httpx

from logging_config import get_logger

logger = get_logger("search_client")

SEARCH_API_URL = "https://space.ai-builders.com/backend/v1/search/"


class SearchClient:
    """Client for the search API."""
    
    def __init__(self):
        self.api_key = os.getenv("SUPER_MIND_API_KEY")
        self.timeout = 30.0
        if self.api_key:
            logger.info(f"SearchClient initialized with API key: {self.api_key[:8]}...")
        else:
            logger.error("SearchClient: SUPER_MIND_API_KEY not found in environment!")
    
    async def search(self, query: str) -> list[dict]:
        """Search for articles matching the query."""
        logger.debug(f"Searching for: {query}")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "keywords": [query]  # API expects a list of keywords
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    SEARCH_API_URL,
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                
                data = response.json()
                logger.debug(f"Search API response keys: {data.keys() if isinstance(data, dict) else type(data)}")
                
                # Parse the actual API response structure:
                # {queries: [{keyword: ..., response: {results: [...], images: [...], ...}}], combined_answer: ...}
                results = []
                queries = data.get("queries", [])
                for q in queries:
                    resp = q.get("response", {})
                    # Try to get results from the response
                    if "results" in resp:
                        for r in resp["results"]:
                            results.append({
                                "url": r.get("url", ""),
                                "title": r.get("title", ""),
                                "content": r.get("content", r.get("snippet", "")),
                                "date": r.get("published_date", r.get("date", ""))
                            })
                    # Also try images as potential sources
                    if "images" in resp and not results:
                        for img in resp.get("images", [])[:3]:  # Limit images
                            if img.get("url"):
                                results.append({
                                    "url": img.get("url", ""),
                                    "title": img.get("description", "Image result"),
                                    "content": img.get("description", ""),
                                    "date": ""
                                })
                
                logger.info(f"Search '{query}' returned {len(results)} results")
                logger.debug(f"First result sample: {results[0] if results else 'None'}")
                return results
        except httpx.HTTPStatusError as e:
            logger.error(f"Search HTTP error: {e.response.status_code} - {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def search_multiple(self, keywords: list[str]) -> list[dict]:
        """Search for multiple keywords and deduplicate results."""
        logger.info(f"Searching for {len(keywords)} keywords")
        
        all_results = []
        seen_urls = set()
        
        for keyword in keywords:
            results = await self.search(keyword)
            for result in results:
                url = result.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_results.append(result)
        
        # Sort by date (newest first)
        # Handle missing/empty dates by putting them at the end
        all_results.sort(key=lambda x: x.get("date") or "", reverse=True)
        
        logger.info(f"Total unique results: {len(all_results)} (sorted by date, newest first)")
        return all_results


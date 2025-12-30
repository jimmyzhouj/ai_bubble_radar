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
        logger.info("SearchClient initialized")
    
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
                results = data.get("results", [])
                logger.info(f"Search '{query}' returned {len(results)} results")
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
        
        logger.info(f"Total unique results: {len(all_results)}")
        return all_results

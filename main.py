"""
FastAPI application entry point for AI Bubble Radar.
"""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

# Load environment variables first
load_dotenv()

from logging_config import setup_logging, get_logger
from models import ScanResult, StoredArticle
from services.scanner import Scanner

# Initialize logging
setup_logging()
logger = get_logger("main")

# Create FastAPI app
app = FastAPI(
    title="AI Bubble Radar",
    description="Monitor signals of potential AI bubble burst",
    version="1.0.0"
)

# Static files
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Scanner instance
scanner = Scanner()


@app.get("/")
async def serve_index():
    """Serve the main HTML page."""
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(index_path)


@app.post("/run-scan", response_model=ScanResult)
async def run_scan():
    """Execute the complete two-stage scan workflow."""
    logger.info("Received /run-scan request")
    try:
        result = await scanner.run_scan()
        return result
    except Exception as e:
        logger.error(f"Scan failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scan-stream")
async def scan_stream():
    """Execute scan with real-time SSE updates."""
    logger.info("Received /scan-stream request (SSE)")
    
    async def event_generator():
        try:
            async for event in scanner.run_scan_stream():
                yield event
        except Exception as e:
            import json
            logger.error(f"Stream scan failed: {e}", exc_info=True)
            yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


@app.post("/clear-storage")
async def clear_storage():
    """Clear all stored articles from the database. Useful for debugging."""
    logger.info("Received /clear-storage request")
    try:
        count = scanner.storage.clear_all()
        return {"message": f"Cleared {count} articles from storage", "count": count}
    except Exception as e:
        logger.error(f"Clear storage failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/statistics")
async def get_statistics():
    """Get aggregate statistics of stored articles.
    
    Returns:
        - total_articles: Total number of stored articles
        - average_relevance_score: Average relevance score (0-100)
        - high_relevance_count: Count of articles with relevance >= 70
        - by_indicator: Article count by indicator category
        - top_risk_signals: Top 10 most frequent risk signals
        - total_unique_signals: Total unique risk signals
    """
    logger.info("Received /api/statistics request")
    try:
        stats = scanner.storage.get_signal_statistics()
        return stats
    except Exception as e:
        logger.error(f"Get statistics failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/articles", response_model=list[StoredArticle])
async def get_articles(
    indicator: Optional[str] = Query(
        None, 
        description="Filter by indicator category: openai_revenue, openai_users, nvidia_earnings, capex_cuts, other"
    )
):
    """Get stored articles, optionally filtered by indicator category."""
    logger.info(f"Received /api/articles request (indicator={indicator})")
    try:
        if indicator:
            articles = scanner.storage.get_articles_by_indicator(indicator)
        else:
            articles = scanner.storage.get_all_articles()
        return articles
    except Exception as e:
        logger.error(f"Get articles failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    # Use PORT from environment variable if available (for deployment), otherwise default to 8008
    port = int(os.getenv("PORT", "8008"))
    uvicorn.run(app, host="0.0.0.0", port=port)


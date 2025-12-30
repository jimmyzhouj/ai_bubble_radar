"""
FastAPI application entry point for AI Bubble Radar.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Load environment variables first
load_dotenv()

from logging_config import setup_logging, get_logger
from models import ScanResult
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)

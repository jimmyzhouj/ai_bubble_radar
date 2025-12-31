"""
Centralized logging configuration for AI Bubble Radar.

Environment Variables:
    LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR). Default: DEBUG
    DEBUG_MODE: Set to "true" for verbose step-by-step logging with separators
"""
import logging
import os
import sys


# Check if debug mode is enabled
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"


class DebugFormatter(logging.Formatter):
    """Custom formatter that adds visual separators in debug mode."""
    
    def format(self, record):
        result = super().format(record)
        # Add step separator for important log levels in debug mode
        if DEBUG_MODE and record.levelno >= logging.INFO:
            return f"\n{'─' * 80}\n{result}\n{'─' * 80}"
        return result


def setup_logging() -> None:
    """Configure logging for the application."""
    log_level = os.getenv("LOG_LEVEL", "DEBUG").upper()
    
    if DEBUG_MODE:
        # Verbose format with more details
        formatter = DebugFormatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(funcName)-20s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        print("\n" + "=" * 80)
        print("🔧 DEBUG MODE ENABLED - Verbose logging active")
        print("=" * 80 + "\n")
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    
    # Console handler to stdout
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)
    
    # ALWAYS reduce noise from third-party libraries
    # These libraries produce excessive DEBUG logs that hide important app info
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("openai._base_client").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the application prefix."""
    return logging.getLogger(f"ai_bubble_radar.{name}")


def debug_step(logger: logging.Logger, step_name: str, details: str = "") -> None:
    """Log a debug step with visual formatting (only in DEBUG_MODE)."""
    if DEBUG_MODE:
        logger.info(f"📍 STEP: {step_name}")
        if details:
            logger.info(f"   Details: {details}")


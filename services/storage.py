"""
SQLite storage for AI Bubble Radar article deduplication.
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from logging_config import get_logger
from models import StoredArticle

logger = get_logger("storage")

# Default database path
DB_PATH = Path(__file__).parent.parent / "data" / "articles.db"


class ArticleStorage:
    """SQLite-based article storage for deduplication."""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._ensure_db()
        logger.info(f"ArticleStorage initialized at: {self.db_path}")
    
    def _ensure_db(self) -> None:
        """Ensure database and table exist."""
        # Create data directory if needed
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    url TEXT PRIMARY KEY,
                    content TEXT,
                    news_date TEXT,
                    store_date TEXT
                )
            """)
            conn.commit()
            logger.debug("Database table ensured")
        finally:
            conn.close()
    
    def url_exists(self, url: str) -> bool:
        """Check if URL has already been analyzed."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
            exists = cursor.fetchone() is not None
            if exists:
                logger.debug(f"URL already exists: {url[:60]}...")
            return exists
        finally:
            conn.close()
    
    def save_article(self, article: StoredArticle) -> None:
        """Save an article to storage."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO articles (url, content, news_date, store_date)
                VALUES (?, ?, ?, ?)
            """, (article.url, article.content, article.news_date, article.store_date))
            conn.commit()
            logger.debug(f"Saved article: {article.url[:60]}...")
        finally:
            conn.close()
    
    def get_all_articles(self) -> list[StoredArticle]:
        """Retrieve all stored articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT url, content, news_date, store_date FROM articles")
            rows = cursor.fetchall()
            articles = [
                StoredArticle(url=row[0], content=row[1], news_date=row[2], store_date=row[3])
                for row in rows
            ]
            logger.info(f"Retrieved {len(articles)} articles from storage")
            return articles
        finally:
            conn.close()
    
    def get_article_count(self) -> int:
        """Get total count of stored articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM articles")
            count = cursor.fetchone()[0]
            return count
        finally:
            conn.close()
    
    def clear_all(self) -> int:
        """Delete all stored articles. Returns count of deleted articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM articles")
            count = cursor.fetchone()[0]
            cursor.execute("DELETE FROM articles")
            conn.commit()
            logger.info(f"Cleared {count} articles from storage")
            return count
        finally:
            conn.close()

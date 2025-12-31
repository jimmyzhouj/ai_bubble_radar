"""
SQLite storage for AI Bubble Radar article deduplication.
"""
import json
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
    """SQLite-based article storage for deduplication and analysis."""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._ensure_db()
        self._migrate_schema()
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
                    store_date TEXT,
                    title TEXT DEFAULT '',
                    relevance_score INTEGER DEFAULT 0,
                    risk_signals TEXT DEFAULT '[]',
                    indicator_category TEXT
                )
            """)
            conn.commit()
            logger.debug("Database table ensured")
        finally:
            conn.close()
    
    def _migrate_schema(self) -> None:
        """Add missing columns for backward compatibility."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Get existing columns
            cursor.execute("PRAGMA table_info(articles)")
            existing_cols = {row[1] for row in cursor.fetchall()}
            
            # Define new columns with defaults
            new_columns = [
                ("title", "TEXT DEFAULT ''"),
                ("relevance_score", "INTEGER DEFAULT 0"),
                ("risk_signals", "TEXT DEFAULT '[]'"),
                ("indicator_category", "TEXT"),
            ]
            
            for col_name, col_def in new_columns:
                if col_name not in existing_cols:
                    cursor.execute(f"ALTER TABLE articles ADD COLUMN {col_name} {col_def}")
                    logger.info(f"Migrated: added column '{col_name}'")
            
            conn.commit()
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
    
    def get_article_by_url(self, url: str) -> StoredArticle | None:
        """Get a stored article by its URL."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT url, content, news_date, store_date, title, relevance_score, risk_signals, indicator_category
                FROM articles WHERE url = ?
            """, (url,))
            row = cursor.fetchone()
            if row:
                return StoredArticle(
                    url=row[0],
                    content=row[1] or "",
                    news_date=row[2],
                    store_date=row[3] or "",
                    title=row[4] or "",
                    relevance_score=row[5] or 0,
                    risk_signals=json.loads(row[6]) if row[6] else [],
                    indicator_category=row[7]
                )
            return None
        finally:
            conn.close()
    
    def save_article(self, article: StoredArticle) -> None:
        """Save an article to storage."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Serialize risk_signals as JSON
            risk_signals_json = json.dumps(article.risk_signals)
            cursor.execute("""
                INSERT OR REPLACE INTO articles 
                (url, content, news_date, store_date, title, relevance_score, risk_signals, indicator_category)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article.url, 
                article.content, 
                article.news_date, 
                article.store_date,
                article.title,
                article.relevance_score,
                risk_signals_json,
                article.indicator_category
            ))
            conn.commit()
            logger.debug(f"Saved article: {article.url[:60]}...")
        finally:
            conn.close()
    
    def _row_to_article(self, row: tuple) -> StoredArticle:
        """Convert a database row to StoredArticle."""
        # Handle risk_signals JSON deserialization
        risk_signals = []
        if row[6]:  # risk_signals column
            try:
                risk_signals = json.loads(row[6])
            except json.JSONDecodeError:
                risk_signals = []
        
        return StoredArticle(
            url=row[0],
            content=row[1] or "",
            news_date=row[2],
            store_date=row[3] or "",
            title=row[4] or "",
            relevance_score=row[5] or 0,
            risk_signals=risk_signals,
            indicator_category=row[7]
        )
    
    def get_all_articles(self) -> list[StoredArticle]:
        """Retrieve all stored articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT url, content, news_date, store_date, title, relevance_score, risk_signals, indicator_category
                FROM articles
                ORDER BY store_date DESC
            """)
            rows = cursor.fetchall()
            articles = [self._row_to_article(row) for row in rows]
            logger.info(f"Retrieved {len(articles)} articles from storage")
            return articles
        finally:
            conn.close()
    
    def get_articles_by_indicator(self, category: str) -> list[StoredArticle]:
        """Retrieve articles filtered by indicator category."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT url, content, news_date, store_date, title, relevance_score, risk_signals, indicator_category
                FROM articles
                WHERE indicator_category = ?
                ORDER BY store_date DESC
            """, (category,))
            rows = cursor.fetchall()
            articles = [self._row_to_article(row) for row in rows]
            logger.info(f"Retrieved {len(articles)} articles for indicator: {category}")
            return articles
        finally:
            conn.close()
    
    def get_signal_statistics(self) -> dict:
        """Get aggregate statistics of stored articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            
            # Total count
            cursor.execute("SELECT COUNT(*) FROM articles")
            total_count = cursor.fetchone()[0]
            
            # Average relevance score
            cursor.execute("SELECT AVG(relevance_score) FROM articles WHERE relevance_score > 0")
            avg_relevance = cursor.fetchone()[0] or 0
            
            # Count by indicator category
            cursor.execute("""
                SELECT indicator_category, COUNT(*) 
                FROM articles 
                WHERE indicator_category IS NOT NULL
                GROUP BY indicator_category
            """)
            by_indicator = {row[0]: row[1] for row in cursor.fetchall()}
            
            # High relevance articles (score >= 70)
            cursor.execute("SELECT COUNT(*) FROM articles WHERE relevance_score >= 70")
            high_relevance_count = cursor.fetchone()[0]
            
            # Collect all risk signals
            cursor.execute("SELECT risk_signals FROM articles WHERE risk_signals != '[]'")
            all_signals = []
            for row in cursor.fetchall():
                try:
                    signals = json.loads(row[0])
                    all_signals.extend(signals)
                except json.JSONDecodeError:
                    pass
            
            # Count signal frequency
            signal_freq = {}
            for signal in all_signals:
                signal_freq[signal] = signal_freq.get(signal, 0) + 1
            
            # Top 10 most frequent signals
            top_signals = sorted(signal_freq.items(), key=lambda x: x[1], reverse=True)[:10]
            
            return {
                "total_articles": total_count,
                "average_relevance_score": round(avg_relevance, 1),
                "high_relevance_count": high_relevance_count,
                "by_indicator": by_indicator,
                "top_risk_signals": top_signals,
                "total_unique_signals": len(signal_freq)
            }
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
    
    def delete_failed_articles(self) -> int:
        """Delete articles that failed to analyze. Returns count of deleted articles."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.cursor()
            # Find articles with 'Analysis failed' title or empty/null content
            cursor.execute("""
                SELECT COUNT(*) FROM articles 
                WHERE title = 'Analysis failed' OR title IS NULL OR title = ''
            """)
            count = cursor.fetchone()[0]
            
            cursor.execute("""
                DELETE FROM articles 
                WHERE title = 'Analysis failed' OR title IS NULL OR title = ''
            """)
            conn.commit()
            logger.info(f"Deleted {count} failed articles from storage")
            return count
        finally:
            conn.close()

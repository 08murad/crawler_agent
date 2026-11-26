
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone


class Storage:

    def __init__(self, database_path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        self.connection = sqlite3.connect(
            str(self.database_path),
            timeout=30
        )

        self.connection.row_factory = sqlite3.Row

        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA synchronous=NORMAL")

        self.create_tables()
        self.migrate_database()

    def create_tables(self):
        with self.connection:

            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS pages (
                    url TEXT PRIMARY KEY,
                    final_url TEXT,
                    status_code INTEGER,
                    title TEXT,
                    description TEXT,
                    canonical_url TEXT,
                    language TEXT,
                    headings TEXT,
                    text TEXT,
                    tables_data TEXT,
                    links TEXT,
                    metadata TEXT,
                    content_hash TEXT,
                    extraction_method TEXT,
                    fetched_at TEXT
                )
            """)

            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS crawl_queue (
                    url TEXT PRIMARY KEY,
                    depth INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    attempts INTEGER DEFAULT 0,
                    last_error TEXT,
                    updated_at TEXT
                )
            """)

            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS crawl_errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT,
                    error TEXT,
                    created_at TEXT
                )
            """)

    def migrate_database(self):
        """
        Add missing columns to an existing database.
        This preserves previously crawled data.
        """

        columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(crawl_queue)"
            ).fetchall()
        }

        with self.connection:

            if "depth" not in columns:
                self.connection.execute("""
                    ALTER TABLE crawl_queue
                    ADD COLUMN depth INTEGER DEFAULT 0
                """)

    def add_url(self, url, depth=0):
        """
        Add a URL to the persistent queue.
        If already queued, retain the smaller crawl depth.
        """

        now = datetime.now(timezone.utc).isoformat()

        with self.connection:
            self.connection.execute("""
                INSERT INTO crawl_queue (
                    url, depth, status, attempts, updated_at
                )
                VALUES (?, ?, 'pending', 0, ?)

                ON CONFLICT(url) DO UPDATE SET
                    depth = MIN(crawl_queue.depth, excluded.depth),
                    updated_at = excluded.updated_at
            """, (url, depth, now))

    def get_pending_urls(self, limit=100):
        """
        Return pending URLs as dictionaries.
        Each item contains url and depth.
        """

        rows = self.connection.execute("""
            SELECT url, depth
            FROM crawl_queue
            WHERE status = 'pending'
            ORDER BY depth ASC, updated_at ASC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    def save_page(self, page):

        now = datetime.now(timezone.utc).isoformat()

        requested_url = page.get("requested_url")

        if not requested_url:
            raise ValueError(
                "Missing requested_url in page data"
            )

        with self.connection:

            self.connection.execute("""
                INSERT INTO pages (
                    url,
                    final_url,
                    status_code,
                    title,
                    description,
                    canonical_url,
                    language,
                    headings,
                    text,
                    tables_data,
                    links,
                    metadata,
                    content_hash,
                    extraction_method,
                    fetched_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(url) DO UPDATE SET
                    final_url=excluded.final_url,
                    status_code=excluded.status_code,
                    title=excluded.title,
                    description=excluded.description,
                    canonical_url=excluded.canonical_url,
                    language=excluded.language,
                    headings=excluded.headings,
                    text=excluded.text,
                    tables_data=excluded.tables_data,
                    links=excluded.links,
                    metadata=excluded.metadata,
                    content_hash=excluded.content_hash,
                    extraction_method=excluded.extraction_method,
                    fetched_at=excluded.fetched_at
            """, (
                requested_url,
                page.get("url", requested_url),
                page.get("status_code"),
                page.get("title", ""),
                page.get("description", ""),
                page.get("canonical_url", ""),
                page.get("language", ""),
                json.dumps(
                    page.get("headings", []),
                    ensure_ascii=False
                ),
                page.get("text", ""),
                json.dumps(
                    page.get("tables", []),
                    ensure_ascii=False
                ),
                json.dumps(
                    page.get("links", []),
                    ensure_ascii=False
                ),
                json.dumps(
                    page.get("metadata", {}),
                    ensure_ascii=False
                ),
                page.get("content_hash", ""),
                page.get("extraction_method", ""),
                now
            ))

            self.connection.execute("""
                UPDATE crawl_queue
                SET status = 'done',
                    last_error = NULL,
                    updated_at = ?
                WHERE url = ?
            """, (now, requested_url))

    def mark_failed(self, url, error, max_attempts=3):

        now = datetime.now(timezone.utc).isoformat()

        with self.connection:

            self.connection.execute("""
                INSERT OR IGNORE INTO crawl_queue (
                    url, depth, status, attempts, updated_at
                )
                VALUES (?, 0, 'pending', 0, ?)
            """, (url, now))

            self.connection.execute("""
                UPDATE crawl_queue
                SET attempts = attempts + 1,
                    status = CASE
                        WHEN attempts + 1 >= ? THEN 'failed'
                        ELSE 'pending'
                    END,
                    last_error = ?,
                    updated_at = ?
                WHERE url = ?
            """, (max_attempts, str(error), now, url))

            self.connection.execute("""
                INSERT INTO crawl_errors (
                    url, error, created_at
                )
                VALUES (?, ?, ?)
            """, (url, str(error), now))

    def get_all_pages(self):

        rows = self.connection.execute("""
            SELECT *
            FROM pages
            ORDER BY url
        """).fetchall()

        results = []

        for row in rows:

            page = dict(row)

            page["requested_url"] = page["url"]

            page["headings"] = json.loads(
                page["headings"] or "[]"
            )

            page["tables"] = json.loads(
                page.pop("tables_data") or "[]"
            )

            page["links"] = json.loads(
                page["links"] or "[]"
            )

            page["metadata"] = json.loads(
                page["metadata"] or "{}"
            )

            results.append(page)

        return results

    def get_errors(self):

        rows = self.connection.execute("""
            SELECT url, error, created_at
            FROM crawl_errors
            ORDER BY id
        """).fetchall()

        return [dict(row) for row in rows]

    def get_statistics(self):

        pages = self.connection.execute(
            "SELECT COUNT(*) FROM pages"
        ).fetchone()[0]

        pending = self.connection.execute("""
            SELECT COUNT(*)
            FROM crawl_queue
            WHERE status = 'pending'
        """).fetchone()[0]

        failed = self.connection.execute("""
            SELECT COUNT(*)
            FROM crawl_queue
            WHERE status = 'failed'
        """).fetchone()[0]

        return {
            "total_pages": pages,
            "pending_pages": pending,
            "failed_pages": failed
        }

    def close(self):
        self.connection.close()

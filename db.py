import sqlite3
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Optional


@dataclass
class Video:
    id: str
    url: str
    title: str
    duration: int
    channel: str
    upload_date: str


@contextmanager
def _conn(db_path: str):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


class DB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init()

    def _init(self):
        with _conn(self.db_path) as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS videos (
                    id          TEXT PRIMARY KEY,
                    url         TEXT NOT NULL,
                    title       TEXT NOT NULL,
                    duration    INTEGER NOT NULL DEFAULT 0,
                    channel     TEXT NOT NULL DEFAULT '',
                    upload_date TEXT NOT NULL DEFAULT '',
                    status      TEXT NOT NULL DEFAULT 'pending',
                    summary     TEXT,
                    error       TEXT,
                    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def is_known(self, video_id: str) -> bool:
        with _conn(self.db_path) as con:
            row = con.execute("SELECT id FROM videos WHERE id = ?", (video_id,)).fetchone()
            return row is not None

    def insert(self, video: Video):
        with _conn(self.db_path) as con:
            con.execute(
                """INSERT OR IGNORE INTO videos (id, url, title, duration, channel, upload_date)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (video.id, video.url, video.title, video.duration, video.channel, video.upload_date),
            )

    def mark_sent(self, video_id: str, summary: dict):
        import json
        with _conn(self.db_path) as con:
            con.execute(
                """UPDATE videos SET status='sent', summary=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (json.dumps(summary, ensure_ascii=False), video_id),
            )

    def mark_skipped(self, video_id: str, reason: str):
        with _conn(self.db_path) as con:
            con.execute(
                """UPDATE videos SET status='skipped', error=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (reason, video_id),
            )

    def mark_error(self, video_id: str, error: str):
        with _conn(self.db_path) as con:
            con.execute(
                """UPDATE videos SET status='error', error=?, updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (error, video_id),
            )

"""SQLite storage for chats, images, and settings."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ..providers import ChatMessage


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chats (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    persona TEXT NOT NULL,
    temperature REAL NOT NULL,
    system_prompt TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS images (
    id TEXT PRIMARY KEY,
    prompt TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    size TEXT NOT NULL,
    quality TEXT NOT NULL,
    style TEXT,
    file_path TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id);
CREATE INDEX IF NOT EXISTS idx_chats_updated ON chats(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_images_created ON images(created_at DESC);
"""

DEFAULT_SETTINGS = {
    "provider": "nvidia",
    "model": "nvidia/nemotron-3.5-bolt-e4b",
    "persona": "Coder",
    "custom_prompt": "",
    "temperature": 0.7,
    "max_tokens": 2048,
    "appearance": "dark",
    "image_model": "gpt-image-2",
    "image_size": "1024x1024",
    "image_quality": "low",
    "image_style": "None",
}


class Storage:
    """Thread-safe SQLite storage."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_db()

    @property
    def conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            self._local.conn = conn
        return conn

    def _init_db(self) -> None:
        with self._transaction() as cur:
            cur.executescript(SCHEMA)
            # Insert default settings if not present
            for key, value in DEFAULT_SETTINGS.items():
                cur.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (key, json.dumps(value)),
                )

    @contextmanager
    def _transaction(self):
        con = self.conn
        con.execute("BEGIN IMMEDIATE")
        try:
            yield con.cursor()
        except BaseException:
            con.execute("ROLLBACK")
            raise
        else:
            con.execute("COMMIT")

    # Settings
    def get_setting(self, key: str, default=None):
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row["value"])
        return default

    def get_all_settings(self) -> dict:
        rows = self.conn.execute("SELECT key, value FROM settings").fetchall()
        return {row["key"]: json.loads(row["value"]) for row in rows}

    def set_setting(self, key: str, value) -> None:
        with self._transaction() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, json.dumps(value)),
            )

    def update_settings(self, **kwargs) -> None:
        with self._transaction() as cur:
            for key, value in kwargs.items():
                cur.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (key, json.dumps(value)),
                )

    # Chats
    def create_chat(
        self,
        provider: str,
        model: str,
        persona: str,
        temperature: float,
        system_prompt: str = "",
        title: str = "New Chat",
    ) -> str:
        chat_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                """INSERT INTO chats (id, title, provider, model, persona, temperature, system_prompt, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (chat_id, title, provider, model, persona, temperature, system_prompt, now, now),
            )
        return chat_id

    def get_chat(self, chat_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone()
        if not row:
            return None
        chat = dict(row)
        chat["messages"] = self.get_messages(chat_id)
        return chat

    def list_chats(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM chats ORDER BY updated_at DESC").fetchall()
        return [dict(row) for row in rows]

    def update_chat(self, chat_id: str, **kwargs) -> None:
        allowed = {"title", "provider", "model", "persona", "temperature", "system_prompt"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [chat_id]
        with self._transaction() as cur:
            cur.execute(f"UPDATE chats SET {set_clause} WHERE id = ?", values)

    def delete_chat(self, chat_id: str) -> bool:
        with self._transaction() as cur:
            cur.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            return cur.rowcount > 0

    def get_messages(self, chat_id: str) -> list[ChatMessage]:
        rows = self.conn.execute(
            "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,)
        ).fetchall()
        return [ChatMessage(role=row["role"], content=row["content"]) for row in rows]

    def add_message(self, chat_id: str, role: str, content: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO messages (chat_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (chat_id, role, content, now),
            )
            cur.execute("UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id))

    def replace_messages(self, chat_id: str, messages: list[ChatMessage]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
            for msg in messages:
                cur.execute(
                    "INSERT INTO messages (chat_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                    (chat_id, msg.role, msg.content, now),
                )
            cur.execute("UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id))

    # Images
    def add_image(
        self,
        prompt: str,
        provider: str,
        model: str,
        size: str,
        quality: str,
        style: str,
        file_path: str,
    ) -> str:
        image_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                """INSERT INTO images (id, prompt, provider, model, size, quality, style, file_path, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (image_id, prompt, provider, model, size, quality, style, file_path, now),
            )
        return image_id

    def list_images(self, limit: int = 100) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM images ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]

    def get_image(self, image_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM images WHERE id = ?", (image_id,)).fetchone()
        return dict(row) if row else None

    def delete_image(self, image_id: str) -> bool:
        with self._transaction() as cur:
            cur.execute("DELETE FROM images WHERE id = ?", (image_id,))
            return cur.rowcount > 0

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn:
            conn.close()
            self._local.conn = None
"""SQLite storage for conversation history."""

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
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    system_prompt TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_convs_updated ON conversations(updated_at DESC);
"""


class ConversationStorage:
    """Thread-safe SQLite storage for conversations."""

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

    def create_conversation(
        self,
        session_id: str,
        provider: str,
        model: str,
        system_prompt: str = "",
    ) -> str:
        conv_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                """INSERT INTO conversations (id, session_id, provider, model, system_prompt, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (conv_id, session_id, provider, model, system_prompt, now, now),
            )
        return conv_id

    def get_conversation(self, conv_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        if not row:
            return None
        conv = dict(row)
        conv["messages"] = self.get_messages(conv_id)
        return conv

    def list_conversations(self, session_id: str | None = None, limit: int = 50) -> list[dict]:
        if session_id:
            rows = self.conn.execute(
                "SELECT * FROM conversations WHERE session_id = ? ORDER BY updated_at DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def update_conversation(self, conv_id: str, **kwargs) -> None:
        allowed = {"session_id", "provider", "model", "system_prompt"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [conv_id]
        with self._transaction() as cur:
            cur.execute(f"UPDATE conversations SET {set_clause} WHERE id = ?", values)

    def delete_conversation(self, conv_id: str) -> bool:
        with self._transaction() as cur:
            cur.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
            return cur.rowcount > 0

    def get_messages(self, conv_id: str) -> list[ChatMessage]:
        rows = self.conn.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id", (conv_id,)
        ).fetchall()
        return [ChatMessage(role=row["role"], content=row["content"]) for row in rows]

    def add_message(self, conv_id: str, role: str, content: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (conv_id, role, content, now),
            )
            cur.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))

    def replace_messages(self, conv_id: str, messages: list[ChatMessage]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
            for msg in messages:
                cur.execute(
                    "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                    (conv_id, msg.role, msg.content, now),
                )
            cur.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn:
            conn.close()
            self._local.conn = None

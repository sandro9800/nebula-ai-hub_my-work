"""Personal Knowledge Assistant — RAG with auth, ownership, and chunking."""

from __future__ import annotations

import os
import shlex
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

import numpy as np
import requests
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = Path(os.environ.get("KNOWLEDGE_DB", "knowledge.db"))
EMBED_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 500      # characters per chunk
CHUNK_OVERLAP = 50    # overlap between chunks
MIN_PASSWORD_LENGTH = 8
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")


class KnowledgeBase:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_db()
        self.model = SentenceTransformer(EMBED_MODEL)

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
            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    source_type TEXT DEFAULT 'text',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS document_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    embedding BLOB,
                    FOREIGN KEY (document_id) REFERENCES documents(id)
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    session_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversation_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    document_id INTEGER NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id),
                    FOREIGN KEY (document_id) REFERENCES documents(id)
                );

                CREATE INDEX IF NOT EXISTS idx_documents_user ON documents(user_id);
                CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);
                CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
                """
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

    # Users & Auth
    def create_user(self, username: str, password: str) -> int:
        username = username.strip()
        if not username:
            raise ValueError("Username is required")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        if self.get_user_by_username(username):
            raise ValueError("Username already exists")
        pw_hash = generate_password_hash(password)
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._transaction() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                    (username, pw_hash, now),
                )
        except sqlite3.IntegrityError:
            raise ValueError("Username already exists") from None
        return int(cur.lastrowid)

    def get_user_by_username(self, username: str) -> Optional[Tuple]:
        return self.conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    def verify_password(self, username: str, password: str) -> Optional[int]:
        user = self.get_user_by_username(username)
        if user and check_password_hash(user[2], password):
            return user[0]
        return None

    # Chunking
    @staticmethod
    def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
        if len(text) <= size:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - overlap
        return chunks

    # Documents
    def add_document(
        self,
        user_id: int,
        title: str,
        content: str,
        source_type: str = "text",
    ) -> int:
        if not content.strip():
            raise ValueError("Document content is empty")

        chunks = self._chunk_text(content)
        embeddings = [
            self.model.encode(chunk, convert_to_numpy=True).astype(np.float32)
            for chunk in chunks
        ]

        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._transaction() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (user_id, title, source_type, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, title, source_type, now),
                )
                doc_id = int(cur.lastrowid)
                for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                    cur.execute(
                        """
                        INSERT INTO document_chunks (document_id, chunk_index, content, embedding)
                        VALUES (?, ?, ?, ?)
                        """,
                        (doc_id, idx, chunk, embedding.tobytes()),
                    )
        except Exception:
            raise
        return doc_id

    def add_pdf(self, user_id: int, title: str, file_path: Path) -> int:
        reader = PdfReader(str(file_path))
        content = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        if not content:
            raise ValueError("No text could be extracted from the PDF.")
        return self.add_document(user_id, title, content, source_type="pdf")

    def list_documents(self, user_id: int) -> List[Tuple[int, str, str, str]]:
        return self.conn.execute(
            """
            SELECT id, title, source_type, created_at
            FROM documents
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()

    def delete_document(self, user_id: int, doc_id: int) -> bool:
        with self._transaction() as cur:
            cur.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))
            cur.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
            return cur.rowcount > 0

    # Retrieval
    def _search_chunks(self, user_id: int, query: str, top_k: int = 5) -> List[Tuple[int, str, float]]:
        query_embedding = self.model.encode(query, convert_to_numpy=True).astype(np.float32)
        rows = self.conn.execute(
            """
            SELECT dc.id, dc.content, dc.embedding, d.id as doc_id, d.title
            FROM document_chunks dc
            JOIN documents d ON dc.document_id = d.id
            WHERE d.user_id = ?
            """,
            (user_id,),
        ).fetchall()

        if not rows:
            return []

        scores = []
        for row in rows:
            emb = np.frombuffer(row["embedding"], dtype=np.float32)
            if emb.size == 0:
                continue
            sim = float(np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb)))
            scores.append((row["doc_id"], row["content"], sim, row["title"]))

        scores.sort(key=lambda x: x[2], reverse=True)
        return [(doc_id, content, score) for doc_id, content, score, _ in scores[:top_k]]

    # Q&A
    def ask(self, user_id: int, query: str, session_id: str = "default") -> Dict[str, Any]:
        results = self._search_chunks(user_id, query, top_k=5)
        if not results:
            context = "No relevant documents found."
            sources = []
        else:
            context_parts = []
            sources = []
            for doc_id, content, score in results:
                context_parts.append(f"[Source: {doc_id}] {content}")
                sources.append({"document_id": doc_id, "score": score, "content": content[:200]})
            context = "\n\n".join(context_parts)

        prompt = f"""You are a helpful assistant. Answer the question using only the provided context.
If the context doesn't contain the answer, say so.

Context:
{context}

Question: {query}

Answer:"""

        try:
            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3, "num_predict": 512},
                },
                timeout=60,
            )
            response.raise_for_status()
            answer = response.json().get("response", "").strip()
        except Exception as e:
            answer = f"Error generating answer: {e}"

        now = datetime.now(timezone.utc).isoformat()
        with self._transaction() as cur:
            cur.execute(
                """
                INSERT INTO conversations (user_id, session_id, question, answer, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, session_id, query, answer, now),
            )
            conv_id = cur.lastrowid
            for src in sources:
                cur.execute(
                    "INSERT INTO conversation_sources (conversation_id, document_id) VALUES (?, ?)",
                    (conv_id, src["document_id"]),
                )

        return {"answer": answer, "sources": sources, "session_id": session_id}

    def get_conversation_history(self, user_id: int, session_id: str = "default", limit: int = 20) -> List[Dict]:
        rows = self.conn.execute(
            """
            SELECT id, question, answer, created_at
            FROM conversations
            WHERE user_id = ? AND session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, session_id, limit),
        ).fetchall()
        return [
            {"id": r["id"], "question": r["question"], "answer": r["answer"], "created_at": r["created_at"]}
            for r in rows
        ]

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn:
            conn.close()
            self._local.conn = None

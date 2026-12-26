import json
import sqlite3
import threading

from app.store.base import Store
from app.store.models import User, Document, Chunk, ChatSession, ChatMessage, new_id, now_iso

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    text TEXT NOT NULL,
    embedding TEXT NOT NULL,
    position INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class SqliteStore(Store):
    """Local-dev / test persistence. Not what gets deployed to Catalyst, but a
    real, durable SQLite file — safe to use for a small single-instance deploy
    too if Catalyst's data store is ever swapped out later."""

    def __init__(self, path: str):
        self._path = path
        self._lock = threading.Lock()
        conn = self._connect()
        conn.executescript(_SCHEMA)
        conn.commit()
        conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    # --- users ---
    def get_user_by_email(self, email: str) -> User | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return self._row_to_user(row) if row else None

    def get_user_by_id(self, user_id: str) -> User | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._row_to_user(row) if row else None

    def create_user(self, email: str, password_hash: str, role: str = "user") -> User:
        user = User(id=new_id(), email=email, password_hash=password_hash, role=role)
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                (user.id, user.email, user.password_hash, user.role, user.created_at),
            )
            conn.commit()
        return user

    def update_user_password(self, user_id: str, new_password_hash: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_password_hash, user_id))
            conn.commit()

    def list_users(self) -> list[User]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY created_at").fetchall()
            return [self._row_to_user(r) for r in rows]

    def count_users(self) -> int:
        with self._lock, self._connect() as conn:
            return conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    # --- documents / chunks ---
    def create_document(self, owner_id: str, title: str) -> Document:
        doc = Document(id=new_id(), owner_id=owner_id, title=title)
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO documents (id, owner_id, title, created_at) VALUES (?, ?, ?, ?)",
                (doc.id, doc.owner_id, doc.title, doc.created_at),
            )
            conn.commit()
        return doc

    def add_chunks(self, document_id: str, chunks: list[Chunk]) -> None:
        with self._lock, self._connect() as conn:
            conn.executemany(
                "INSERT INTO chunks (id, document_id, text, embedding, position) VALUES (?, ?, ?, ?, ?)",
                [(c.id, document_id, c.text, json.dumps(c.embedding), c.position) for c in chunks],
            )
            conn.commit()

    def all_chunks(self) -> list[Chunk]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM chunks").fetchall()
            return [
                Chunk(
                    id=r["id"],
                    document_id=r["document_id"],
                    text=r["text"],
                    embedding=json.loads(r["embedding"]),
                    position=r["position"],
                )
                for r in rows
            ]

    def list_documents(self, owner_id: str) -> list[Document]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM documents WHERE owner_id = ? ORDER BY created_at DESC", (owner_id,)
            ).fetchall()
            return [Document(id=r["id"], owner_id=r["owner_id"], title=r["title"], created_at=r["created_at"]) for r in rows]

    # --- chat ---
    def create_chat_session(self, user_id: str, title: str) -> ChatSession:
        session = ChatSession(id=new_id(), user_id=user_id, title=title)
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO chat_sessions (id, user_id, title, summary, created_at) VALUES (?, ?, ?, ?, ?)",
                (session.id, session.user_id, session.title, session.summary, session.created_at),
            )
            conn.commit()
        return session

    def get_chat_session(self, session_id: str) -> ChatSession | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM chat_sessions WHERE id = ?", (session_id,)).fetchone()
            return self._row_to_session(row) if row else None

    def list_chat_sessions(self, user_id: str) -> list[ChatSession]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_sessions WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
            ).fetchall()
            return [self._row_to_session(r) for r in rows]

    def update_session_summary(self, session_id: str, summary: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE chat_sessions SET summary = ? WHERE id = ?", (summary, session_id))
            conn.commit()

    def add_message(self, session_id: str, role: str, content: str) -> ChatMessage:
        msg = ChatMessage(id=new_id(), session_id=session_id, role=role, content=content)
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO chat_messages (id, session_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
                (msg.id, msg.session_id, msg.role, msg.content, msg.created_at),
            )
            conn.commit()
        return msg

    def get_messages(self, session_id: str) -> list[ChatMessage]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at", (session_id,)
            ).fetchall()
            return [
                ChatMessage(id=r["id"], session_id=r["session_id"], role=r["role"], content=r["content"], created_at=r["created_at"])
                for r in rows
            ]

    # --- helpers ---
    @staticmethod
    def _row_to_user(row) -> User:
        return User(id=row["id"], email=row["email"], password_hash=row["password_hash"], role=row["role"], created_at=row["created_at"])

    @staticmethod
    def _row_to_session(row) -> ChatSession:
        return ChatSession(id=row["id"], user_id=row["user_id"], title=row["title"], summary=row["summary"], created_at=row["created_at"])

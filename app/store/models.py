from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid


def new_id() -> str:
    return uuid.uuid4().hex


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class User:
    id: str
    email: str
    password_hash: str
    role: str = "user"  # "admin" or "user"
    created_at: str = field(default_factory=now_iso)


@dataclass
class Document:
    id: str
    owner_id: str
    title: str
    created_at: str = field(default_factory=now_iso)


@dataclass
class Chunk:
    id: str
    document_id: str
    text: str
    embedding: list[float]
    position: int


@dataclass
class ChatSession:
    id: str
    user_id: str
    title: str
    summary: str = ""
    created_at: str = field(default_factory=now_iso)


@dataclass
class ChatMessage:
    id: str
    session_id: str
    role: str  # "user" or "assistant"
    content: str
    created_at: str = field(default_factory=now_iso)

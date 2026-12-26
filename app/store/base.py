from abc import ABC, abstractmethod

from app.store.models import User, Document, Chunk, ChatSession, ChatMessage


class Store(ABC):
    """Persistence interface. Two implementations: SqliteStore (local dev/tests)
    and CatalystStore (production, backed by Zoho Catalyst Data Store). Routes
    and RAG logic depend only on this interface, never on a concrete backend."""

    # --- users ---
    @abstractmethod
    def get_user_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> User | None: ...

    @abstractmethod
    def create_user(self, email: str, password_hash: str, role: str = "user") -> User: ...

    @abstractmethod
    def update_user_password(self, user_id: str, new_password_hash: str) -> None: ...

    @abstractmethod
    def list_users(self) -> list[User]: ...

    @abstractmethod
    def count_users(self) -> int: ...

    # --- documents / chunks ---
    @abstractmethod
    def create_document(self, owner_id: str, title: str) -> Document: ...

    @abstractmethod
    def add_chunks(self, document_id: str, chunks: list[Chunk]) -> None: ...

    @abstractmethod
    def all_chunks(self) -> list[Chunk]: ...

    @abstractmethod
    def list_documents(self, owner_id: str) -> list[Document]: ...

    # --- chat ---
    @abstractmethod
    def create_chat_session(self, user_id: str, title: str) -> ChatSession: ...

    @abstractmethod
    def get_chat_session(self, session_id: str) -> ChatSession | None: ...

    @abstractmethod
    def list_chat_sessions(self, user_id: str) -> list[ChatSession]: ...

    @abstractmethod
    def update_session_summary(self, session_id: str, summary: str) -> None: ...

    @abstractmethod
    def add_message(self, session_id: str, role: str, content: str) -> ChatMessage: ...

    @abstractmethod
    def get_messages(self, session_id: str) -> list[ChatMessage]: ...

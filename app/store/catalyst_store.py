"""
Production store backed by Zoho Catalyst Data Store, used when
STORE_BACKEND=catalyst (i.e. when this app is actually deployed on Catalyst
AppSail). Requires the `zcatalyst-sdk` package (see requirements-catalyst.txt).

NOT exercised by the test suite here (no live Catalyst project is reachable
from this environment) — it follows the documented Python SDK pattern
(app.datastore().table(name).insert_row/insert_rows/get_rows/zcql) but should
be smoke-tested against the real project right after the first deploy, before
trusting it with real user data.

Required tables (create these once in the Catalyst console, or let
provision_catalyst_tables.py create them via the management API):
  Users(RowID, Email, PasswordHash, Role, CreatedAt)
  Documents(RowID, OwnerId, Title, CreatedAt)
  Chunks(RowID, DocumentId, Text, Embedding, Position)   -- Embedding stored as JSON text
  ChatSessions(RowID, UserId, Title, Summary, CreatedAt)
  ChatMessages(RowID, SessionId, Role, Content, CreatedAt)
"""
import json

from app.store.base import Store
from app.store.models import User, Document, Chunk, ChatSession, ChatMessage, now_iso


class CatalystStore(Store):
    def __init__(self, catalyst_app):
        # `catalyst_app` is the object returned by zcatalyst_sdk.initialize(req)
        # inside a request handler; the SDK is request-scoped.
        self._datastore = catalyst_app.datastore()
        self._zcql = catalyst_app.zcql()

    def _table(self, name: str):
        return self._datastore.table(name)

    # --- users ---
    def get_user_by_email(self, email: str) -> User | None:
        safe_email = email.replace("'", "''")
        rows = self._zcql.execute_query(
            f"SELECT RowID, Email, PasswordHash, Role, CreatedAt FROM Users WHERE Email = '{safe_email}'"
        )
        if not rows:
            return None
        return self._row_to_user(rows[0]["Users"])

    def get_user_by_id(self, user_id: str) -> User | None:
        row = self._table("Users").get_row(user_id)
        return self._row_to_user(row) if row else None

    def create_user(self, email: str, password_hash: str, role: str = "user") -> User:
        row = self._table("Users").insert_row(
            {"Email": email, "PasswordHash": password_hash, "Role": role, "CreatedAt": now_iso()}
        )
        return self._row_to_user(row)

    def update_user_password(self, user_id: str, new_password_hash: str) -> None:
        self._table("Users").update_row({"ROWID": user_id, "PasswordHash": new_password_hash})

    def list_users(self) -> list[User]:
        # The real zcatalyst-sdk Table has no get_all_rows(); only paged/iterable
        # reads exist (get_paged_rows / get_iterable_rows). Verified against the
        # SDK source (datastore/_table.py) rather than assumed.
        rows = list(self._table("Users").get_iterable_rows())
        return [self._row_to_user(r) for r in rows]

    def count_users(self) -> int:
        return len(list(self._table("Users").get_iterable_rows()))

    # --- documents / chunks ---
    def create_document(self, owner_id: str, title: str) -> Document:
        row = self._table("Documents").insert_row({"OwnerId": owner_id, "Title": title, "CreatedAt": now_iso()})
        return Document(id=str(row["ROWID"]), owner_id=owner_id, title=title, created_at=row["CreatedAt"])

    def add_chunks(self, document_id: str, chunks: list[Chunk]) -> None:
        rows = [
            {"DocumentId": document_id, "Text": c.text, "Embedding": json.dumps(c.embedding), "Position": c.position}
            for c in chunks
        ]
        self._table("Chunks").insert_rows(rows)

    def all_chunks(self) -> list[Chunk]:
        rows = list(self._table("Chunks").get_iterable_rows())
        return [
            Chunk(
                id=str(r["ROWID"]),
                document_id=r["DocumentId"],
                text=r["Text"],
                embedding=json.loads(r["Embedding"]),
                position=int(r["Position"]),
            )
            for r in rows
        ]

    def list_documents(self, owner_id: str) -> list[Document]:
        safe_owner = owner_id.replace("'", "''")
        rows = self._zcql.execute_query(
            f"SELECT RowID, OwnerId, Title, CreatedAt FROM Documents WHERE OwnerId = '{safe_owner}'"
        )
        return [
            Document(id=str(r["Documents"]["ROWID"]), owner_id=r["Documents"]["OwnerId"],
                      title=r["Documents"]["Title"], created_at=r["Documents"]["CreatedAt"])
            for r in rows
        ]

    # --- chat ---
    def create_chat_session(self, user_id: str, title: str) -> ChatSession:
        row = self._table("ChatSessions").insert_row(
            {"UserId": user_id, "Title": title, "Summary": "", "CreatedAt": now_iso()}
        )
        return ChatSession(id=str(row["ROWID"]), user_id=user_id, title=title, created_at=row["CreatedAt"])

    def get_chat_session(self, session_id: str) -> ChatSession | None:
        row = self._table("ChatSessions").get_row(session_id)
        if not row:
            return None
        return ChatSession(id=str(row["ROWID"]), user_id=row["UserId"], title=row["Title"],
                             summary=row.get("Summary", ""), created_at=row["CreatedAt"])

    def list_chat_sessions(self, user_id: str) -> list[ChatSession]:
        safe_uid = user_id.replace("'", "''")
        rows = self._zcql.execute_query(
            f"SELECT RowID, UserId, Title, Summary, CreatedAt FROM ChatSessions WHERE UserId = '{safe_uid}'"
        )
        return [
            ChatSession(id=str(r["ChatSessions"]["ROWID"]), user_id=r["ChatSessions"]["UserId"],
                         title=r["ChatSessions"]["Title"], summary=r["ChatSessions"].get("Summary", ""),
                         created_at=r["ChatSessions"]["CreatedAt"])
            for r in rows
        ]

    def update_session_summary(self, session_id: str, summary: str) -> None:
        self._table("ChatSessions").update_row({"ROWID": session_id, "Summary": summary})

    def add_message(self, session_id: str, role: str, content: str) -> ChatMessage:
        row = self._table("ChatMessages").insert_row(
            {"SessionId": session_id, "Role": role, "Content": content, "CreatedAt": now_iso()}
        )
        return ChatMessage(id=str(row["ROWID"]), session_id=session_id, role=role, content=content, created_at=row["CreatedAt"])

    def get_messages(self, session_id: str) -> list[ChatMessage]:
        safe_sid = session_id.replace("'", "''")
        rows = self._zcql.execute_query(
            f"SELECT RowID, SessionId, Role, Content, CreatedAt FROM ChatMessages WHERE SessionId = '{safe_sid}' ORDER BY CreatedAt"
        )
        return [
            ChatMessage(id=str(r["ChatMessages"]["ROWID"]), session_id=r["ChatMessages"]["SessionId"],
                         role=r["ChatMessages"]["Role"], content=r["ChatMessages"]["Content"],
                         created_at=r["ChatMessages"]["CreatedAt"])
            for r in rows
        ]

    @staticmethod
    def _row_to_user(row) -> User:
        return User(
            id=str(row["ROWID"]), email=row["Email"], password_hash=row["PasswordHash"],
            role=row["Role"], created_at=row["CreatedAt"],
        )

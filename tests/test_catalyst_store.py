"""
CatalystStore has no live Catalyst project to test against in this environment
(see its module docstring), so it has never actually been exercised -- it was
written against assumptions about the zcatalyst-sdk API rather than the real
source. This fake reproduces exactly the methods the real SDK's Table/Zcql
classes expose (verified against the installed zcatalyst-sdk package source:
datastore/_table.py and zcql.py) -- deliberately NOT a convenience superset,
so a call to a method the real SDK lacks (e.g. the get_all_rows() that this
suite caught) fails here the same way it would against the real service.
"""
import itertools

import pytest

from app.store.catalyst_store import CatalystStore
from app.store.models import Chunk


class _FakeTable:
    """Mirrors zcatalyst_sdk.datastore._table.Table's real method set."""

    def __init__(self, rows_by_id: dict):
        self._rows = rows_by_id
        self._id_counter = itertools.count(1)

    def insert_row(self, row: dict) -> dict:
        return self.insert_rows([row])[0]

    def insert_rows(self, row_list: list[dict]) -> list[dict]:
        out = []
        for row in row_list:
            rowid = str(next(self._id_counter))
            full = {"ROWID": rowid, **row}
            self._rows[rowid] = full
            out.append(full)
        return out

    def get_row(self, row_id):
        return self._rows.get(str(row_id))

    def get_paged_rows(self, next_token=None, max_rows=None):
        all_rows = list(self._rows.values())
        return {"data": all_rows, "next_token": None}

    def get_iterable_rows(self):
        yield from self._rows.values()

    def update_row(self, row: dict):
        return self.update_rows([row])[0]

    def update_rows(self, row_list: list[dict]):
        out = []
        for row in row_list:
            rowid = str(row["ROWID"])
            self._rows[rowid].update({k: v for k, v in row.items() if k != "ROWID"})
            out.append(self._rows[rowid])
        return out

    # NOTE: deliberately no get_all_rows() -- the real SDK doesn't have one.


class _FakeDatastore:
    def __init__(self):
        self._tables: dict[str, _FakeTable] = {}

    def table(self, name: str) -> _FakeTable:
        return self._tables.setdefault(name, _FakeTable({}))


class _FakeZcql:
    """Mimics execute_query's real nested-by-table-name response shape."""

    def __init__(self, datastore: _FakeDatastore):
        self._datastore = datastore

    def execute_query(self, query: str):
        # Minimal parser: "SELECT ... FROM <Table> WHERE <Col> = '<val>'"
        import re
        m = re.search(r"FROM\s+(\w+)(?:\s+WHERE\s+(\w+)\s*=\s*'([^']*)')?", query)
        table_name, col, val = m.group(1), m.group(2), m.group(3)
        table = self._datastore.table(table_name)
        rows = list(table.get_iterable_rows())
        if col is not None:
            rows = [r for r in rows if str(r.get(col)) == val]
        return [{table_name: r} for r in rows]


class _FakeCatalystApp:
    def __init__(self):
        self._datastore = _FakeDatastore()
        self._zcql = _FakeZcql(self._datastore)

    def datastore(self):
        return self._datastore

    def zcql(self):
        return self._zcql


@pytest.fixture
def store():
    return CatalystStore(_FakeCatalystApp())


def test_create_and_get_user_by_email(store):
    created = store.create_user("a@example.com", "hash123", role="admin")
    assert created.email == "a@example.com"
    fetched = store.get_user_by_email("a@example.com")
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.role == "admin"


def test_get_user_by_email_missing_returns_none(store):
    assert store.get_user_by_email("nobody@example.com") is None


def test_list_users_and_count_users(store):
    # This is the regression test for the get_all_rows() bug: list_users/
    # count_users must work against a Table that only has get_iterable_rows/
    # get_paged_rows, exactly like the real SDK.
    store.create_user("one@example.com", "h1")
    store.create_user("two@example.com", "h2")
    assert store.count_users() == 2
    emails = {u.email for u in store.list_users()}
    assert emails == {"one@example.com", "two@example.com"}


def test_update_user_password(store):
    user = store.create_user("a@example.com", "oldhash")
    store.update_user_password(user.id, "newhash")
    assert store.get_user_by_id(user.id).password_hash == "newhash"


def test_document_and_chunks_roundtrip(store):
    doc = store.create_document("owner-1", "My Doc")
    chunks = [
        Chunk(id="unused", document_id=doc.id, text="hello", embedding=[0.1, 0.2], position=0),
        Chunk(id="unused", document_id=doc.id, text="world", embedding=[0.3, 0.4], position=1),
    ]
    store.add_chunks(doc.id, chunks)
    all_chunks = store.all_chunks()
    assert len(all_chunks) == 2
    assert {c.text for c in all_chunks} == {"hello", "world"}
    # Embeddings round-trip through JSON correctly (stored as JSON text).
    by_text = {c.text: c for c in all_chunks}
    assert by_text["hello"].embedding == [0.1, 0.2]


def test_list_documents_by_owner(store):
    store.create_document("owner-1", "Doc A")
    store.create_document("owner-2", "Doc B")
    docs = store.list_documents("owner-1")
    assert len(docs) == 1
    assert docs[0].title == "Doc A"


def test_chat_session_and_messages_roundtrip(store):
    session = store.create_chat_session("user-1", "Chat Title")
    store.update_session_summary(session.id, "a running summary")
    refreshed = store.get_chat_session(session.id)
    assert refreshed.summary == "a running summary"

    store.add_message(session.id, "user", "hi there")
    store.add_message(session.id, "assistant", "hello!")
    messages = store.get_messages(session.id)
    assert [m.content for m in messages] == ["hi there", "hello!"]

    sessions = store.list_chat_sessions("user-1")
    assert len(sessions) == 1
    assert sessions[0].id == session.id

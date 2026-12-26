import os
import tempfile

import pytest

# Force sqlite + fake LLM for every test, regardless of any local .env.
os.environ.setdefault("STORE_BACKEND", "sqlite")
os.environ.setdefault("XAI_API_KEY", "")
os.environ.setdefault("SESSION_SECRET", "test-secret")


@pytest.fixture
def tmp_db_path():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.remove(path)  # SqliteStore creates it fresh on first use
    yield path
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture
def store(tmp_db_path):
    from app.store.sqlite_store import SqliteStore
    return SqliteStore(tmp_db_path)


@pytest.fixture
def fake_llm():
    from app.llm.fake_client import FakeLLMClient
    return FakeLLMClient()


@pytest.fixture
def client(store, fake_llm, monkeypatch):
    """A TestClient wired, via FastAPI dependency_overrides, to the isolated
    per-test `store`/`fake_llm` fixtures above -- never the app's real
    lru_cache'd singletons, so tests never touch a shared ./rag.db or make a
    network call."""
    from app.deps import get_store_dep
    from app.llm import get_llm
    import app.main as main_module

    # The startup event normally bootstraps the admin account via the real
    # get_store() singleton; skip that and bootstrap directly on our test
    # store instead, so the override below is the only store ever touched.
    monkeypatch.setattr(main_module, "bootstrap_admin", lambda: None)

    from app.security import hash_password
    store.create_user("admin@example.com", hash_password("admin-pass-123"), role="admin")

    main_module.app.dependency_overrides[get_store_dep] = lambda: store
    main_module.app.dependency_overrides[get_llm] = lambda: fake_llm

    # base_url must be https:// - the login route sets secure=True cookies,
    # and httpx's cookie jar (used by TestClient) drops secure cookies on a
    # plain http:// base_url, which otherwise silently breaks every
    # subsequent "logged in" request in a test.
    from fastapi.testclient import TestClient
    with TestClient(main_module.app, base_url="https://testserver") as c:
        yield c

    main_module.app.dependency_overrides.clear()

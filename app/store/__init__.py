from functools import lru_cache

from app.config import settings
from app.store.base import Store
from app.store.sqlite_store import SqliteStore


@lru_cache
def get_store() -> Store:
    """Only ever used for the sqlite (local dev) backend -- it's a safe
    process-wide singleton since SqliteStore manages its own file locking.
    The catalyst backend is request-scoped and built per-request in
    app.deps.get_store_dep instead, never cached here."""
    if settings.store_backend == "sqlite":
        return SqliteStore(settings.sqlite_path)
    raise ValueError(
        f"get_store() doesn't support STORE_BACKEND={settings.store_backend!r} "
        "(catalyst is built per-request in app.deps.get_store_dep)"
    )

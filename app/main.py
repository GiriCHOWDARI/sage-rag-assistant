from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.security import hash_password
from app.store import get_store
from app.routes import auth_routes, admin_routes, docs_routes, chat_routes


def bootstrap_admin() -> None:
    """Creates the first admin account from .env if the user table is empty,
    so there's always a way in on a fresh deploy. Only runs for the sqlite
    backend: get_store() can't build a per-request CatalystStore at startup
    (no incoming request to read auth context from), so on a Catalyst deploy
    the first admin row is inserted directly into the Users table instead
    (see provisioning notes in the README)."""
    if settings.store_backend != "sqlite":
        return
    store = get_store()
    if store.count_users() == 0:
        store.create_user(settings.admin_email, hash_password(settings.admin_password), role="admin")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap_admin()
    yield


app = FastAPI(title="RAG v2", lifespan=lifespan)

app.include_router(auth_routes.router)
app.include_router(admin_routes.router)
app.include_router(docs_routes.router)
app.include_router(chat_routes.router)

_static_dir = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=_static_dir, html=True), name="static")

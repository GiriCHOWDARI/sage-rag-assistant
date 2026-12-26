from fastapi import Depends, HTTPException, Request, status

from app.config import settings
from app.security import read_session_token
from app.store import get_store
from app.store.base import Store
from app.store.models import User


def get_store_dep(request: Request) -> Store:
    if settings.store_backend == "catalyst":
        # Catalyst's Python SDK is request-scoped: it reads auth/context off
        # the incoming request's headers (docs show Flask's `request`, which
        # exposes `.headers.get(...)` -- Starlette's Request does too, so
        # this should duck-type correctly, but it has NOT been exercised
        # against a live Catalyst project from this environment. Smoke-test
        # this path (any endpoint) right after deploy, before trusting it.
        import zcatalyst_sdk
        from app.store.catalyst_store import CatalystStore
        return CatalystStore(zcatalyst_sdk.initialize(req=request))
    return get_store()


def get_current_user(request: Request, store: Store = Depends(get_store_dep)) -> User:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    payload = read_session_token(token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired or invalid")
    user = store.get_user_by_id(payload["uid"])
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User no longer exists")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.deps import get_store_dep, require_admin
from app.security import hash_password
from app.store.base import Store
from app.store.models import User
from app.validation import Email

router = APIRouter(prefix="/api/admin", tags=["admin"])


class CreateUserRequest(BaseModel):
    email: Email
    password: str
    role: str = "user"


@router.post("/users")
def create_user(
    body: CreateUserRequest,
    _admin: User = Depends(require_admin),
    store: Store = Depends(get_store_dep),
):
    if store.get_user_by_email(body.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with that email already exists")
    if len(body.password) < 8:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Password must be at least 8 characters")
    if body.role not in ("admin", "user"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "role must be 'admin' or 'user'")
    user = store.create_user(body.email, hash_password(body.password), role=body.role)
    return {"id": user.id, "email": user.email, "role": user.role}


@router.get("/users")
def list_users(_admin: User = Depends(require_admin), store: Store = Depends(get_store_dep)):
    return [{"id": u.id, "email": u.email, "role": u.role, "created_at": u.created_at} for u in store.list_users()]


class ResetPasswordRequest(BaseModel):
    new_password: str


@router.post("/users/{user_id}/reset-password")
def reset_user_password(
    user_id: str,
    body: ResetPasswordRequest,
    _admin: User = Depends(require_admin),
    store: Store = Depends(get_store_dep),
):
    """Lets the admin set a new temporary password for a user who forgot
    theirs (there's no email-based recovery flow - see README)."""
    if not store.get_user_by_id(user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such user")
    if len(body.new_password) < 8:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Password must be at least 8 characters")
    store.update_user_password(user_id, hash_password(body.new_password))
    return {"ok": True}

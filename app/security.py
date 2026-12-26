"""
Auth primitives: password hashing (passlib/bcrypt) + signed, httpOnly session
cookies (itsdangerous). No third-party auth SaaS is used (no Catalyst-equivalent
of NextAuth/Clerk exists for this stack), so this is deliberately built from
well-vetted primitives rather than hand-rolled crypto:
  - passwords are hashed with bcrypt (passlib), never stored or logged in plain text
  - the session cookie holds only a user id + role, signed (not encrypted data,
    but tamper-proof) with itsdangerous, set httpOnly+secure+samesite=lax
  - every request re-verifies the signature and expiry server-side (see deps.py)
"""
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_serializer = URLSafeTimedSerializer(settings.session_secret, salt="rag-v2-session")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_session_token(user_id: str, role: str) -> str:
    return _serializer.dumps({"uid": user_id, "role": role})


def read_session_token(token: str) -> dict | None:
    """Returns the payload if the token is valid and not expired, else None."""
    try:
        return _serializer.loads(token, max_age=settings.session_max_age_seconds)
    except (BadSignature, SignatureExpired):
        return None

import time

from app.security import (
    hash_password, verify_password, create_session_token, read_session_token, _serializer,
)


def test_password_hash_roundtrip():
    h = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", h)
    assert not verify_password("wrong password", h)


def test_password_hash_is_not_plaintext():
    h = hash_password("my-password")
    assert h != "my-password"


def test_session_token_roundtrip():
    token = create_session_token("user-123", "admin")
    payload = read_session_token(token)
    assert payload == {"uid": "user-123", "role": "admin"}


def test_tampered_session_token_is_rejected():
    token = create_session_token("user-123", "user")
    # Flip a character in the payload segment (before the first '.'), not the
    # trailing signature character: base64's last character in an incomplete
    # group can have "don't care" bits, so some single-character edits there
    # decode to the exact same bytes and the test would pass for the wrong
    # reason (or flake). Tampering the payload guarantees the signature not
    # matching the (now different) payload.
    payload_segment, _, rest = token.partition(".")
    mid = len(payload_segment) // 2
    flipped_char = "a" if payload_segment[mid] != "a" else "b"
    tampered_payload = payload_segment[:mid] + flipped_char + payload_segment[mid + 1:]
    tampered = tampered_payload + "." + rest
    assert tampered != token
    assert read_session_token(tampered) is None


def test_expired_session_token_is_rejected(monkeypatch):
    from app.config import settings
    token = create_session_token("user-123", "user")
    monkeypatch.setattr(settings, "session_max_age_seconds", 1)
    time.sleep(3.0)  # comfortably past the 1-second max_age, clear of itsdangerous's integer-second rounding
    assert read_session_token(token) is None

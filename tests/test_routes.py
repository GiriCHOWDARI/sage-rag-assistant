def test_login_fails_with_wrong_password(client):
    res = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "wrong"})
    assert res.status_code == 401


def test_login_succeeds_and_sets_session_cookie(client):
    res = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    assert res.status_code == 200
    assert res.json()["role"] == "admin"
    assert "rag_session" in res.cookies


def test_me_requires_login(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_after_login(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.get("/api/auth/me")
    assert res.status_code == 200
    assert res.json()["email"] == "admin@example.com"


def test_non_admin_cannot_create_users(client):
    # admin creates an ordinary user, then that user tries to hit the admin API
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    client.post("/api/admin/users", json={"email": "bob@example.com", "password": "bobpass123", "role": "user"})
    client.post("/api/auth/logout")

    client.post("/api/auth/login", json={"email": "bob@example.com", "password": "bobpass123"})
    res = client.post("/api/admin/users", json={"email": "eve@example.com", "password": "evepass123"})
    assert res.status_code == 403


def test_admin_can_create_user_and_list_users(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.post("/api/admin/users", json={"email": "bob@example.com", "password": "bobpass123"})
    assert res.status_code == 200

    res = client.get("/api/admin/users")
    emails = [u["email"] for u in res.json()]
    assert "admin@example.com" in emails and "bob@example.com" in emails


def test_duplicate_user_email_is_rejected(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    client.post("/api/admin/users", json={"email": "bob@example.com", "password": "bobpass123"})
    res = client.post("/api/admin/users", json={"email": "bob@example.com", "password": "anotherpass123"})
    assert res.status_code == 409


def test_change_password_then_old_password_fails(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.post(
        "/api/auth/change-password",
        json={"current_password": "admin-pass-123", "new_password": "newpass1234"},
    )
    assert res.status_code == 200
    client.post("/api/auth/logout")

    res = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    assert res.status_code == 401
    res = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "newpass1234"})
    assert res.status_code == 200


def test_ingest_and_chat_end_to_end(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.post("/api/documents", json={"title": "Doc", "text": "The capital of France is Paris. " * 10})
    assert res.status_code == 200

    res = client.post("/api/chat/sessions", json={"title": "s1"})
    session_id = res.json()["id"]

    res = client.post(f"/api/chat/sessions/{session_id}/messages", json={"message": "What's the capital of France?"})
    assert res.status_code == 200
    assert "reply" in res.json()

    res = client.get(f"/api/chat/sessions/{session_id}/messages")
    roles = [m["role"] for m in res.json()]
    assert roles == ["user", "assistant"]


def test_user_cannot_read_another_users_chat_session(client):
    # admin creates bob and carol
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    client.post("/api/admin/users", json={"email": "bob@example.com", "password": "bobpass123"})
    client.post("/api/admin/users", json={"email": "carol@example.com", "password": "carolpass123"})
    client.post("/api/auth/logout")

    client.post("/api/auth/login", json={"email": "bob@example.com", "password": "bobpass123"})
    res = client.post("/api/chat/sessions", json={"title": "bob's session"})
    bob_session_id = res.json()["id"]
    client.post("/api/auth/logout")

    client.post("/api/auth/login", json={"email": "carol@example.com", "password": "carolpass123"})
    res = client.get(f"/api/chat/sessions/{bob_session_id}/messages")
    assert res.status_code == 404


def test_admin_can_reset_a_users_password(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.post("/api/admin/users", json={"email": "bob@example.com", "password": "bobpass123"})
    bob_id = res.json()["id"]

    res = client.post(f"/api/admin/users/{bob_id}/reset-password", json={"new_password": "resetpass123"})
    assert res.status_code == 200
    client.post("/api/auth/logout")

    assert client.post("/api/auth/login", json={"email": "bob@example.com", "password": "bobpass123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "bob@example.com", "password": "resetpass123"}).status_code == 200


def test_reset_password_for_unknown_user_404s(client):
    client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-pass-123"})
    res = client.post("/api/admin/users/not-a-real-id/reset-password", json={"new_password": "resetpass123"})
    assert res.status_code == 404

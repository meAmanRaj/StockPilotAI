from datetime import timedelta

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from tests.conftest import auth_headers, register_workspace


def test_register_and_login_success(client: TestClient) -> None:
    reg = register_workspace(
        client,
        workspace_name="Acme Warehousing",
        full_name="Alice Admin",
        email="alice@acme.example",
        password="SecurePassword123!",
    )
    assert reg["user"]["email"] == "alice@acme.example"
    assert reg["user"]["role"] == "admin"
    assert reg["token_type"] == "bearer"
    assert reg["expires_in"] > 0

    me_res = client.get("/api/v1/auth/me", headers=auth_headers(reg["access_token"]))
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "alice@acme.example"

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.example", "password": "SecurePassword123!"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["access_token"]


def test_register_duplicate_email_fails(client: TestClient) -> None:
    register_workspace(client, "WS One", "User One", "dup@example.com")
    res = client.post(
        "/api/v1/auth/register",
        json={
            "workspace_name": "WS Two",
            "full_name": "User Two",
            "email": "dup@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "CONFLICT"


def test_login_invalid_password_fails(client: TestClient) -> None:
    register_workspace(client, "WS One", "User One", "user@example.com", password="CorrectPassword123!")
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "AUTHENTICATION_ERROR"


def test_expired_jwt_token_rejected(client: TestClient) -> None:
    reg = register_workspace(client, "WS One", "User One", "expired@example.com")
    expired_token, _ = create_access_token(
        subject=str(reg["user"]["id"]),
        workspace_id=reg["user"]["workspace_id"],
        role="admin",
        expires_delta=timedelta(seconds=-10),
    )
    res = client.get("/api/v1/auth/me", headers=auth_headers(expired_token))
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "AUTHENTICATION_ERROR"

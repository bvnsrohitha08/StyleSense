"""Focused tests for the standalone StyleSense mock API and cookie-JWT auth."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

MOCK_DIR = Path(__file__).resolve().parents[1]
if str(MOCK_DIR) not in sys.path:
    sys.path.insert(0, str(MOCK_DIR))

from auth import SESSION_COOKIE_NAME, create_mock_jwt  # noqa: E402
from main import create_mock_app  # noqa: E402
from state import mock_state  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    mock_state.reset()
    app = create_mock_app()
    return TestClient(app)


def test_health_identifies_mock_mode(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["mode"] == "mock"
    assert body["mock"] is True


def test_registration_and_duplicate_rejection(client: TestClient) -> None:
    res = client.post(
        "/api/auth/register",
        json={
            "fullName": "Neha Tester",
            "full_name": "Neha Tester",
            "email": "Neha.Tester@Example.com",
            "password": "Password123!",
        },
    )
    assert res.status_code == 201
    user = res.json()["user"]
    assert user["email"] == "neha.tester@example.com"
    assert user["fullName"] == "Neha Tester"
    assert "password" not in res.text
    assert "password_hash" not in res.text
    assert SESSION_COOKIE_NAME in client.cookies

    dup = client.post(
        "/api/auth/register",
        json={
            "fullName": "Neha Dup",
            "email": "neha.tester@example.com",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409
    assert "message" in dup.json()


def test_login_invalid_credentials_and_user_isolation(client: TestClient) -> None:
    bad = client.post(
        "/api/auth/login",
        json={"email": "maya.demo@example.com", "password": "WrongPassword"},
    )
    assert bad.status_code == 401
    assert "message" in bad.json()

    ok = client.post(
        "/api/auth/login",
        json={"email": "maya.demo@example.com", "password": "DemoPass!2026"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "maya.demo@example.com"

    profile = client.get("/api/auth/profile")
    assert profile.status_code == 200
    assert profile.json()["user"]["id"] == "demo-user-1"
    assert "arjun.demo@example.com" not in profile.text


def test_unauthorized_invalid_and_expired_jwt_rejection(client: TestClient) -> None:
    assert client.get("/api/auth/profile").status_code == 401

    client.cookies.set(SESSION_COOKIE_NAME, "not-a-valid-jwt")
    assert client.get("/api/auth/profile").status_code == 401

    expired_token, _ = create_mock_jwt(
        user_id="demo-user-1",
        email="maya.demo@example.com",
        ttl_seconds=-10,
    )
    client.cookies.set(SESSION_COOKIE_NAME, expired_token)
    assert client.get("/api/auth/profile").status_code == 401


def test_logout_revokes_session_and_clears_cookie(client: TestClient) -> None:
    login_res = client.post(
        "/api/auth/login",
        json={"email": "maya.demo@example.com", "password": "DemoPass!2026"},
    )
    assert login_res.status_code == 200
    issued_cookie = client.cookies.get(SESSION_COOKIE_NAME)
    assert issued_cookie

    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert client.get("/api/auth/profile").status_code == 401

    # Replaying the logged-out JWT fails due to jti revocation
    client.cookies.set(SESSION_COOKIE_NAME, issued_cookie)
    assert client.get("/api/auth/profile").status_code == 401


def test_cors_preflight_allows_local_vite_origins(client: TestClient) -> None:
    for origin in ("http://127.0.0.1:5173", "http://localhost:5173"):
        res = client.options(
            "/api/auth/login",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == origin
        assert res.headers.get("access-control-allow-credentials") == "true"

"""Tests for the FastAPI backend: health, login and security (no AI calls)."""

from fastapi.testclient import TestClient

from app.api.main import app
from app.config import settings

client = TestClient(app)


def login() -> dict:
    r = client.post("/auth/token", data={"username": settings.demo_username, "password": settings.demo_password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_protected_endpoints_need_a_token():
    assert client.get("/documents").status_code == 401
    assert client.post("/chat", json={"message": "hi"}).status_code == 401
    assert client.post("/route", json={"message": "hi"}).status_code == 401


def test_wrong_password_is_rejected():
    r = client.post("/auth/token", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_fake_token_is_rejected():
    assert client.get("/documents", headers={"Authorization": "Bearer not-a-real-token"}).status_code == 401


def test_list_documents_and_invoices_with_token():
    with TestClient(app) as c:  # "with" runs the startup code (creates the tables)
        headers = login()
        assert c.get("/documents", headers=headers).status_code == 200
        assert c.get("/invoices", headers=headers).status_code == 200


def test_unsupported_file_type_is_rejected():
    with TestClient(app) as c:
        r = c.post("/documents", headers=login(), files={"file": ("virus.exe", b"MZ...")})
        assert r.status_code == 400


def test_empty_chat_message_is_rejected():
    assert client.post("/chat", headers=login(), json={"message": ""}).status_code == 422

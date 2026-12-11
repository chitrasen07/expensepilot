import time
from uuid import UUID, uuid5

import jwt
import pytest
from fastapi.testclient import TestClient

from app.main import app

SECRET = "test-secret-test-secret-test-secret-12"
ISSUER = "https://example.supabase.co/auth/v1"


def auth_header(email: str) -> dict[str, str]:
    token = jwt.encode(
        {
            "sub": str(uuid5(UUID("00000000-0000-0000-0000-000000000000"), email)),
            "aud": "authenticated",
            "iss": ISSUER,
            "role": "authenticated",
            "email": email,
            "exp": int(time.time()) + 3600,
        },
        SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client(pool):
    with TestClient(app) as http:
        yield http


def test_health_and_auth_wall(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert client.get("/api/expenses").status_code == 401
    assert client.get("/api/expenses", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401
    mcp = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert mcp.status_code == 401


def test_rest_expense_flow_is_workspace_scoped(client):
    ada = auth_header("ada@example.com")
    grace = auth_header("grace@example.com")
    created = client.post(
        "/api/expenses",
        headers=ada,
        json={
            "merchant": "Northwind",
            "amount": "42.50",
            "category": "Software",
            "expense_date": "2026-12-02",
            "currency": "usd",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["amount"] == "42.50"
    assert body["currency"] == "USD"
    expense_id = body["id"]
    assert client.get(f"/api/expenses/{expense_id}", headers=grace).status_code == 404
    assert client.get("/api/expenses", headers=ada).json()["total"] == 1
    assert client.post(f"/api/expenses/{expense_id}/approve", headers=ada).status_code == 200
    edited = client.patch(f"/api/expenses/{expense_id}", headers=ada, json={"amount": "50.00"})
    assert edited.status_code == 409
    summary = client.get("/api/expenses/summary", headers=ada)
    assert summary.json()["by_category"][0]["total"] == "42.50"
    exported = client.get("/api/expenses/export", headers=ada)
    assert exported.status_code == 200
    assert "Northwind" in exported.text
    assert exported.headers["content-type"].startswith("text/csv")

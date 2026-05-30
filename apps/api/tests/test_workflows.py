"""Smoke tests for the workflows endpoints.

Uses an in-memory SQLite DB (via sqlalchemy.url override) so the test doesn't
require Postgres. Production parity is verified by the e2e suite that runs
against a real Postgres in CI.
"""
import os
import pytest
from httpx import ASGITransport, AsyncClient

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["DEV_AUTH"] = "1"


@pytest.fixture
async def client():
    from sbp_api.db import Base, get_engine
    from sbp_api.main import app

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_create_and_list_workflow(client):
    body = {
        "name": "Login",
        "description": "",
        "steps": [
            {"kind": "navigate", "url": "https://example.com"},
            {"kind": "click", "intent": "sign in button"},
        ],
    }
    r = await client.post("/workflows", json=body, headers={"X-Org-Id": "org_test"})
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["name"] == "Login"
    assert created["version"] == 0
    assert created["orgId"] == "org_test"

    r = await client.get("/workflows", headers={"X-Org-Id": "org_test"})
    assert r.status_code == 200
    assert len(r.json()) == 1


async def test_workflow_isolation_across_orgs(client):
    body = {"name": "x", "description": "", "steps": [{"kind": "navigate", "url": "https://a.com"}]}
    await client.post("/workflows", json=body, headers={"X-Org-Id": "org_a"})
    r = await client.get("/workflows", headers={"X-Org-Id": "org_b"})
    assert r.status_code == 200
    assert r.json() == []

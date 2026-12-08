"""Readiness reports DOWN when a dependency is missing."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import health


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(health.router)
    with TestClient(app) as test_client:
        yield test_client


def _set(monkeypatch, llm=True, rag=True, db=True):
    monkeypatch.setattr(health, "llm_service", SimpleNamespace(is_available=llm))
    monkeypatch.setattr(health, "rag_service", SimpleNamespace(is_ready=rag))

    async def database_ok():
        return db

    monkeypatch.setattr(health, "_database_ok", database_ok)


def test_ready_when_everything_is_up(client, monkeypatch):
    _set(monkeypatch)
    response = client.get("/ai/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "UP"


@pytest.mark.parametrize("missing", ["llm", "rag", "db"])
def test_not_ready_without_a_dependency(client, monkeypatch, missing):
    _set(monkeypatch, **{missing: False})
    response = client.get("/ai/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "DOWN"


def test_liveness_stays_up(client, monkeypatch):
    _set(monkeypatch, rag=False)
    assert client.get("/ai/health").status_code == 200

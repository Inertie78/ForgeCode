# examples/fastapi-mini/tests/test_main.py

"""Tests de l'API FastAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_hello() -> None:
    """GET /hello retourne le message attendu."""
    client = TestClient(app)
    response = client.get("/hello")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, ForgeCode!"}

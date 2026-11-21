# examples/fastapi-mini/app/main.py

"""API FastAPI minimale."""

from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="ForgeCode Example")


@app.get("/hello")
def hello() -> dict[str, str]:
    """Endpoint de salutation."""
    return {"message": "Hello, ForgeCode!"}

"""Pytest configuration.

  • Forces LLM_PROVIDER=mock so tests don't make outbound calls
  • Provides a `client` fixture wired to the FastAPI app
  • Disables Lobster Trap enforcement (the proxy isn't running during unit tests)
"""

from __future__ import annotations

import os

os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("EMBEDDING_PROVIDER", "mock")
os.environ.setdefault("LOBSTER_ENFORCED", "false")

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)

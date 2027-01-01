"""Test configuration.

Points the app at a throwaway SQLite database and KB directory and clears
any Azure/Zendesk credentials *before* the app is imported, so tests never
touch a developer's real ``.env``, database, or cloud resources.
"""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="support-agent-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp / 'test.db'}"
os.environ["KB_STORAGE_PATH"] = str(_tmp / "kb")
os.environ["DEFAULT_ORG_ID"] = "org_test"
for _var in (
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_CHAT_DEPLOYMENT",
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    "AZURE_OPENAI_DEPLOYMENT_NAME",
    "ZENDESK_WEBHOOK_TOKEN",
):
    os.environ[_var] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def ticket(client):
    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Laptop will not boot",
            "initial_message": "My laptop shows a boot error and will not start.",
            "customer": {"name": "Test Customer", "email": "customer@example.com"},
            "tags": ["hardware"],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()

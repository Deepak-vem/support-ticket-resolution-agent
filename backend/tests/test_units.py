"""Unit tests for configuration handling and pure helper services."""

from app.core.config import Settings
from app.services.kb_ingestion import KBIngestionService
from app.services.zendesk_ingestion import ZendeskIngestionService


def test_settings_have_safe_local_defaults(monkeypatch):
    for var in ("DATABASE_URL", "DEFAULT_ORG_ID", "CHROMA_HOST", "KB_STORAGE_PATH"):
        monkeypatch.delenv(var, raising=False)
    settings = Settings(_env_file=None)
    assert settings.database_url.startswith("sqlite:///")
    assert settings.default_org_id
    assert settings.azure_openai_api_key is None


def test_placeholder_credentials_are_treated_as_unset():
    settings = Settings(
        _env_file=None,
        azure_openai_api_key="your-azure-openai-api-key",
        azure_openai_endpoint="https://your-resource-name.openai.azure.com/",
        zendesk_webhook_token="",
    )
    assert settings.azure_openai_api_key is None
    assert settings.azure_openai_endpoint is None
    assert settings.zendesk_webhook_token is None


def test_cors_origin_list_parsing():
    settings = Settings(_env_file=None, cors_origins="http://a.example, http://b.example")
    assert settings.cors_origin_list == ["http://a.example", "http://b.example"]


def test_chunk_text_covers_input_with_overlap():
    service = KBIngestionService.__new__(KBIngestionService)  # skip RAG setup
    chunks = service.chunk_text("a" * 2500, chunk_size=1200, overlap=200)
    assert len(chunks) == 3
    assert all(len(chunk) <= 1200 for chunk in chunks)
    assert service.chunk_text("") == []


def test_zendesk_payload_mapping():
    mapped = ZendeskIngestionService().map_webhook_to_ticket(
        {"comment": {"body": "Help please"}, "requester": {"email": "c@example.com"}}
    )
    assert mapped.subject == "Zendesk Ticket"
    assert mapped.initial_message == "Help please"
    assert mapped.customer.email == "c@example.com"

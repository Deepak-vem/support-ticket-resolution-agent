import logging

from app.core.config import settings


class AzureOpenAIService:
    def __init__(self) -> None:
        self.chat_deployment = settings.azure_openai_chat_deployment or settings.azure_openai_deployment_name
        self.embedding_deployment = settings.azure_openai_embedding_deployment
        self.is_configured = bool(settings.azure_openai_api_key and settings.azure_openai_endpoint)
        self.client = None
        if self.is_configured:
            if not settings.azure_openai_api_version:
                raise RuntimeError("AZURE_OPENAI_API_VERSION is required when Azure OpenAI is configured")
            from openai import AzureOpenAI

            self.client = AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                azure_endpoint=settings.azure_openai_endpoint,
                api_version=settings.azure_openai_api_version,
            )

    def classify_and_draft(self, ticket_text: str, kb_context: str, tone: str = "professional") -> dict:
        if not self.is_configured or self.client is None:
            raise RuntimeError("Azure OpenAI is not configured")
        if not self.chat_deployment:
            raise RuntimeError("AZURE_OPENAI_CHAT_DEPLOYMENT or AZURE_OPENAI_DEPLOYMENT_NAME must be set")

        system_prompt = (
            "You are a support resolution assistant. Return strict JSON with keys: "
            "category, subcategory, sentiment, priority, language, confidence, rationale_short, reply_text, solution_text, safety_flags. "
            "Do not invent policy; if uncertain ask for clarifying information."
        )
        user_prompt = (
            f"Ticket:\n{ticket_text}\n\n"
            f"KB Context:\n{kb_context}\n\n"
            f"Tone: {tone}"
        )
        try:
            request_payload = {
                "model": self.chat_deployment,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            deployment_name = (self.chat_deployment or "").lower()
            if not deployment_name.startswith("gpt-5"):
                request_payload["temperature"] = 0.2

            response = self.client.chat.completions.create(**request_payload)
            content = response.choices[0].message.content
            import json

            return json.loads(content)
        except Exception as exc:
            logging.getLogger(__name__).error("Azure chat call failed: %s", exc)
            raise RuntimeError("Azure chat generation failed") from exc

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not self.is_configured or self.client is None:
            raise RuntimeError("Azure OpenAI embeddings are not configured")
        if not self.embedding_deployment:
            raise RuntimeError("AZURE_OPENAI_EMBEDDING_DEPLOYMENT must be set")

        try:
            result = self.client.embeddings.create(
                model=self.embedding_deployment,
                input=texts,
            )
            return [item.embedding for item in result.data]
        except Exception as exc:
            logging.getLogger(__name__).error("Azure embeddings call failed: %s", exc)
            raise RuntimeError("Azure embeddings generation failed") from exc

    def get_configuration_status(self) -> dict:
        return {
            "configured": self.is_configured,
            "chat_deployment": self.chat_deployment,
            "embedding_deployment": self.embedding_deployment,
            "embedding_enabled": bool(self.embedding_deployment),
        }

import httpx

from app.config import settings
from app.llm.base import LLMClient

_BASE_URL = "https://api.x.ai/v1"


class GrokClient(LLMClient):
    """Uses xAI's Grok API for both chat completions and embeddings
    (confirmed current: https://docs.x.ai/developers/rest-api-reference/inference/embeddings,
    schema is OpenAI-compatible)."""

    def __init__(self, api_key: str | None = None, chat_model: str | None = None, embed_model: str | None = None):
        self._api_key = api_key or settings.xai_api_key
        self._chat_model = chat_model or settings.xai_chat_model
        self._embed_model = embed_model or settings.xai_embed_model
        self._client = httpx.Client(
            base_url=_BASE_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            timeout=60.0,
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.post(
            "/embeddings",
            json={"model": self._embed_model, "input": texts, "encoding_format": "float"},
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        # API returns items possibly out of input order; each carries its own index.
        ordered = sorted(data, key=lambda d: d.get("index", 0))
        return [item["embedding"] for item in ordered]

    def chat(self, messages: list[dict]) -> str:
        resp = self._client.post(
            "/chat/completions",
            json={"model": self._chat_model, "messages": messages},
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

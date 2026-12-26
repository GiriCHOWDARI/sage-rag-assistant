import httpx

from app.config import settings
from app.llm.base import LLMClient
from app.llm.tfidf import embed_text

_BASE_URL = "https://api.groq.com/openai/v1"


class GroqClient(LLMClient):
    """Chat via Groq's OpenAI-compatible chat-completions API. Embeddings are
    computed locally (see app/llm/tfidf.py) since Groq has no embeddings
    endpoint -- see that module's docstring for why and the trade-off."""

    def __init__(self, api_key: str | None = None, chat_model: str | None = None):
        self._api_key = api_key or settings.groq_api_key
        self._chat_model = chat_model or settings.groq_chat_model
        self._client = httpx.Client(
            base_url=_BASE_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            timeout=60.0,
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [embed_text(t) for t in texts]

    def chat(self, messages: list[dict]) -> str:
        resp = self._client.post(
            "/chat/completions",
            json={"model": self._chat_model, "messages": messages},
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

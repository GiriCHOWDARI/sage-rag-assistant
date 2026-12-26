import hashlib

from app.llm.base import LLMClient


class FakeLLMClient(LLMClient):
    """Deterministic, offline stand-in for tests and local dev without an API
    key. Embeddings are a hash-based bag-of-words vector (similar texts land
    closer together, enough to exercise retrieval logic); chat() just echoes
    something plausible referencing the prompt, so route/flow tests can assert
    on structure without needing real model output."""

    DIM = 32

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.DIM
        for word in text.lower().split():
            h = int(hashlib.sha256(word.encode()).hexdigest(), 16)
            vec[h % self.DIM] += 1.0
        norm = sum(v * v for v in vec) ** 0.5
        if norm:
            vec = [v / norm for v in vec]
        return vec

    def chat(self, messages: list[dict]) -> str:
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return f"[fake-llm reply based on: {last_user[:80]}]"

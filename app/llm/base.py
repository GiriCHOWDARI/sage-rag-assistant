from abc import ABC, abstractmethod


class LLMClient(ABC):
    """Everything the RAG/chat logic needs from an LLM provider. Grok is the
    real implementation; a deterministic fake is used in tests so the test
    suite never needs a live API key."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Returns one embedding vector per input text, same order."""

    @abstractmethod
    def chat(self, messages: list[dict]) -> str:
        """messages: [{"role": "system"|"user"|"assistant", "content": str}, ...]
        Returns the assistant's reply text."""

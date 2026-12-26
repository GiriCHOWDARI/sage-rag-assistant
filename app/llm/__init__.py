from functools import lru_cache

from app.config import settings
from app.llm.base import LLMClient


@lru_cache
def get_llm() -> LLMClient:
    if settings.groq_api_key:
        from app.llm.groq_client import GroqClient
        return GroqClient()
    if settings.xai_api_key:
        from app.llm.grok_client import GrokClient
        return GrokClient()
    # No key configured (e.g. running tests) -> deterministic fake, never a
    # silent network call that would fail anyway.
    from app.llm.fake_client import FakeLLMClient
    return FakeLLMClient()

"""Dependency-free, deterministic text embedding via the hashing trick
(a fixed-width bag-of-words vector, à la sklearn's HashingVectorizer /
Vowpal Wabbit).

Why this exists: Groq is a chat-completions provider only -- it has no
embeddings endpoint (confirmed against console.groq.com/docs/models and
community.groq.com as of this deploy). Rather than add a second provider
and a second API key just for embeddings, retrieval here runs on a local,
zero-dependency lexical vectorizer: no model weights, no network call, no
extra deploy size.

Trade-off to be explicit about: this is a *lexical* (keyword-overlap)
retriever, not a semantic one. It will not match "car" to "automobile" the
way a transformer embedding model would. For small, keyword-rich knowledge
bases (which is what a portfolio/demo RAG app indexes) this is adequate;
if semantic recall over paraphrased queries matters more than staying
free and dependency-free, swap in a real embeddings provider (OpenAI,
Gemini, Together AI, etc.) behind this same `embed_text` signature.
"""
import hashlib
import math
import re

DIM = 512
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _hash_index(token: str) -> int:
    digest = hashlib.sha1(token.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % DIM


_ROUND_DP = 6  # see note below


def embed_text(text: str) -> list[float]:
    """Returns a DIM-length, L2-normalized vector. Cosine similarity between
    two such vectors behaves like a standard sparse bag-of-words retriever."""
    vec = [0.0] * DIM
    tokens = _tokenize(text)
    if not tokens:
        return vec
    for tok in tokens:
        vec[_hash_index(tok)] += 1.0
    # Sublinear (log-scaled) term frequency -- dampens the effect of a
    # single very-repeated word dominating the vector.
    vec = [1.0 + math.log(v) if v > 0 else 0.0 for v in vec]
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    # Round to 6 decimal places. Two reasons: (1) full float repr (~17
    # significant digits) carries far more precision than cosine similarity
    # over a bag-of-words vector can use or needs; (2) Catalyst Data Store's
    # Chunks.Embedding column is a text(10000) field, and a dense, high-token-
    # diversity chunk's full-precision JSON-serialized vector measured at
    # ~10,598 chars in testing -- over that cap, which would fail the insert.
    # Rounded, the same worst case serializes to ~4,950 chars, comfortably
    # under the limit with margin for future DIM growth.
    return [round(v, _ROUND_DP) for v in vec]

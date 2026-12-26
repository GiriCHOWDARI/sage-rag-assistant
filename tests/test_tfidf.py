import json
import math
import random
import string

from app.llm.tfidf import embed_text, DIM

# Catalyst Data Store's Chunks.Embedding column is text(10000); see
# app/llm/tfidf.py's docstring note on why the vector is rounded.
_CATALYST_EMBEDDING_COLUMN_CAP = 10_000


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def test_vector_shape_and_normalization():
    vec = embed_text("hello world")
    assert len(vec) == DIM
    norm = math.sqrt(sum(v * v for v in vec))
    # Vectors are rounded to 6dp before being returned (see tfidf.py), which
    # introduces a small, expected deviation from a mathematically exact 1.0.
    assert abs(norm - 1.0) < 1e-5


def test_empty_text_gives_zero_vector():
    vec = embed_text("")
    assert vec == [0.0] * DIM


def test_identical_text_has_similarity_one():
    vec = embed_text("the quick brown fox")
    assert abs(_cos(vec, vec) - 1.0) < 1e-9


def test_deterministic_same_input_same_output():
    assert embed_text("repeatable please") == embed_text("repeatable please")


def test_embedding_json_fits_catalyst_text_column_cap():
    # Worst case: a chunk with very high lexical diversity (most of the 512
    # hashed buckets land a nonzero value). This is realistic for dense
    # technical text, not just adversarial random input.
    random.seed(42)
    words = ["".join(random.choices(string.ascii_lowercase, k=8)) for _ in range(2000)]
    vec = embed_text(" ".join(words))
    serialized_len = len(json.dumps(vec))
    assert serialized_len < _CATALYST_EMBEDDING_COLUMN_CAP, (
        f"embedding JSON is {serialized_len} chars, at or over Catalyst's "
        f"{_CATALYST_EMBEDDING_COLUMN_CAP}-char Chunks.Embedding column cap"
    )


def test_related_text_scores_higher_than_unrelated():
    doc = embed_text("The RAG v2 application is deployed on Zoho Catalyst AppSail.")
    related_query = embed_text("Where is RAG v2 deployed?")
    unrelated_query = embed_text("My favorite food is pizza with extra cheese.")
    assert _cos(doc, related_query) > _cos(doc, unrelated_query)

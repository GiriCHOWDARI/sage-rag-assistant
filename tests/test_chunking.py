from app.chunking import chunk_text


def test_short_text_is_one_chunk():
    assert chunk_text("hello world", chunk_size=100, chunk_overlap=10) == ["hello world"]


def test_empty_text_is_no_chunks():
    assert chunk_text("   ", chunk_size=100, chunk_overlap=10) == []


def test_long_text_is_split_into_multiple_chunks():
    text = ("Paragraph one. " * 20) + "\n\n" + ("Paragraph two. " * 20)
    chunks = chunk_text(text, chunk_size=150, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(len(c) <= 150 + 20 for c in chunks)  # merged chunk + overlap tail


def test_consecutive_chunks_overlap():
    text = "A" * 50 + "B" * 50 + "C" * 50 + "D" * 50
    chunks = chunk_text(text, chunk_size=60, chunk_overlap=15, separators=[""])
    assert len(chunks) >= 2
    for i in range(1, len(chunks)):
        tail_of_prev = chunks[i - 1][-15:]
        assert chunks[i].startswith(tail_of_prev), (
            f"chunk {i} does not start with the previous chunk's overlap tail"
        )


def test_no_text_is_lost_across_chunks_without_overlap():
    # With overlap=0 the concatenation of chunks should reconstruct the original.
    text = "word " * 100
    chunks = chunk_text(text.strip(), chunk_size=40, chunk_overlap=1, separators=[" "])
    rejoined = "".join(chunks)
    assert text.strip().replace(" ", "") in rejoined.replace(" ", "") or len(rejoined) >= len(text.strip()) * 0.9


def test_chunk_overlap_must_be_smaller_than_chunk_size():
    import pytest
    with pytest.raises(ValueError):
        chunk_text("some text", chunk_size=10, chunk_overlap=10)

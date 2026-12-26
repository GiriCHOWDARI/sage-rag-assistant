from app.rag import ingest_document, retrieve, answer_query


def test_ingest_creates_chunks_with_embeddings(store, fake_llm):
    doc_id = ingest_document(store, fake_llm, "owner-1", "Doc", "The sky is blue. " * 50)
    chunks = store.all_chunks()
    assert len(chunks) > 0
    assert all(c.document_id == doc_id for c in chunks)
    assert all(len(c.embedding) == fake_llm.DIM for c in chunks)


def test_retrieve_returns_more_relevant_chunk_first(store, fake_llm):
    ingest_document(store, fake_llm, "owner-1", "Cats", "Cats are small furry mammals that purr.")
    ingest_document(store, fake_llm, "owner-1", "Rockets", "Rockets use combustion to reach orbit.")
    results = retrieve(store, fake_llm, "Tell me about cats and purring", top_k=1)
    assert len(results) == 1
    assert "cat" in results[0].text.lower() or "purr" in results[0].text.lower()


def test_retrieve_with_no_documents_returns_empty(store, fake_llm):
    assert retrieve(store, fake_llm, "anything") == []


def test_answer_query_persists_user_and_assistant_messages(store, fake_llm):
    ingest_document(store, fake_llm, "owner-1", "Doc", "Some context text about Python.")
    session = store.create_chat_session("owner-1", "Test session")
    reply = answer_query(store, fake_llm, session.id, "What is this about?")
    assert isinstance(reply, str) and reply
    messages = store.get_messages(session.id)
    assert [m.role for m in messages] == ["user", "assistant"]
    assert messages[0].content == "What is this about?"
    assert messages[1].content == reply


def test_answer_query_unknown_session_raises(store, fake_llm):
    import pytest
    with pytest.raises(ValueError):
        answer_query(store, fake_llm, "not-a-real-session", "hi")

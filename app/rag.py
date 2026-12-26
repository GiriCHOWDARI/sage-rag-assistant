import math

from app.chunking import chunk_text
from app.llm.base import LLMClient
from app.store.base import Store
from app.store.models import Chunk, new_id

TOP_K = 4
SUMMARY_EVERY_N_MESSAGES = 6


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def ingest_document(store: Store, llm: LLMClient, owner_id: str, title: str, text: str) -> str:
    """Chunks `text`, embeds every chunk, stores it. Returns the new document id."""
    pieces = chunk_text(text)
    if not pieces:
        raise ValueError("Document has no extractable text")
    embeddings = llm.embed(pieces)
    document = store.create_document(owner_id, title)
    chunks = [
        Chunk(id=new_id(), document_id=document.id, text=piece, embedding=emb, position=i)
        for i, (piece, emb) in enumerate(zip(pieces, embeddings))
    ]
    store.add_chunks(document.id, chunks)
    return document.id


def retrieve(store: Store, llm: LLMClient, query: str, top_k: int = TOP_K) -> list[Chunk]:
    all_chunks = store.all_chunks()
    if not all_chunks:
        return []
    [query_embedding] = llm.embed([query])
    scored = [(cosine_similarity(query_embedding, c.embedding), c) for c in all_chunks]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [c for _, c in scored[:top_k]]


def build_prompt(query: str, context_chunks: list[Chunk], history: list[dict], summary: str) -> list[dict]:
    context_text = "\n\n---\n\n".join(c.text for c in context_chunks) or "(no relevant context found)"
    system = (
        "You are a helpful assistant answering questions using the provided context. "
        "If the context doesn't contain the answer, say so plainly instead of guessing.\n\n"
        f"Conversation summary so far: {summary or '(none yet)'}\n\n"
        f"Context:\n{context_text}"
    )
    messages = [{"role": "system", "content": system}, *history, {"role": "user", "content": query}]
    return messages


def answer_query(store: Store, llm: LLMClient, session_id: str, query: str) -> str:
    session = store.get_chat_session(session_id)
    if session is None:
        raise ValueError("Unknown chat session")

    context_chunks = retrieve(store, llm, query)
    history_msgs = store.get_messages(session_id)
    history = [{"role": m.role, "content": m.content} for m in history_msgs]

    prompt = build_prompt(query, context_chunks, history, session.summary)
    reply = llm.chat(prompt)

    store.add_message(session_id, "user", query)
    store.add_message(session_id, "assistant", reply)

    all_msgs = store.get_messages(session_id)
    if len(all_msgs) % SUMMARY_EVERY_N_MESSAGES == 0:
        _update_summary(store, llm, session_id, all_msgs)

    return reply


def _update_summary(store: Store, llm: LLMClient, session_id: str, messages) -> None:
    transcript = "\n".join(f"{m.role}: {m.content}" for m in messages)
    summary = llm.chat([
        {"role": "system", "content": "Summarize this conversation in 2-3 sentences, keeping key facts and decisions."},
        {"role": "user", "content": transcript},
    ])
    store.update_session_summary(session_id, summary)

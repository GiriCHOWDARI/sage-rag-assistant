# Sage

A from-scratch RAG chat assistant: recursive+overlapping chunking, embeddings
and chat via Groq's hosted API (xAI Grok also supported), cosine-similarity
retrieval, persisted chat history with running summaries, email+password auth
(admin adds users, users reset their own password), client-side file upload
into the knowledge base, and a Claude.ai-style chat UI. Deployed on Zoho
Catalyst AppSail with Catalyst Data Store as the database.

**Live demo:** https://ragv2-app-50049465443.development.catalystappsail.in

## Documentation

[`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md) — architecture, the ingestion/retrieval flow, and
a glossary of every non-obvious term used in this project (chunking, embeddings, cosine similarity,
RBAC, and more).

## Screens

- **Sign in** — email/password, warm minimal card.
- **Chat** — flat sidebar of past chats, plain-text assistant replies vs.
  bubbled user messages, pill-shaped composer, and a knowledge-base panel on
  the right with drag-and-drop file upload (`.txt`/`.md`/`.csv`/`.json`/`.log`;
  anything that looks binary is rejected with a clear message instead of being
  silently mangled).
- **Admin** — add/disable users, reset passwords, assign roles.

## Local dev

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GROQ_API_KEY (or XAI_API_KEY) for real answers;
                        # leave both blank to use the deterministic offline fake LLM
uvicorn app.main:app --reload
```

Visit `http://localhost:8000` — log in with `ADMIN_EMAIL`/`ADMIN_PASSWORD`
from `.env` (defaults: `admin@example.com` / `change_me_on_first_login`).

## Tests

```bash
pytest
```

```
43 passed, 1 warning in 15.96s
```

All 43 tests run against `STORE_BACKEND=sqlite` and a deterministic fake LLM —
no network call or API key needed.

## Architecture

- `app/chunking.py` — recursive, overlapping text splitter (no LangChain dependency)
- `app/llm/` — `LLMClient` interface; `GroqClient` (real, Groq API), `GrokClient`
  (real, xAI API), and `FakeLLMClient` (tests/offline dev)
- `app/store/` — `Store` interface; `SqliteStore` (local dev) and `CatalystStore`
  (production, Zoho Catalyst Data Store) — verified against a live Catalyst project
- `app/rag.py` — ingest, cosine-similarity retrieval, chat orchestration + periodic summary
- `app/routes/` — auth, admin (user management), documents, chat
- `app/static/` — login/chat/admin pages (vanilla JS, no build step)

## Known tradeoffs (flagged, not hidden)

- **Vector search is in-app cosine similarity**, not a native vector index —
  Catalyst Data Store has no vector column type. Fine at hundreds-to-low-
  thousands of chunks; would need a real vector DB (pgvector, etc.) past that.
- **File upload reads files client-side** (`FileReader`, plain-text only) rather
  than parsing `multipart/form-data` server-side — a deliberate tradeoff to stay
  under the AppSail deploy-size limit. PDFs/DOCX aren't extracted; paste the text
  or export to plain text first.
- **Password reset requires knowing the current password** (no email-based
  "forgot password" flow) — matches what was asked (admin sets a temp
  password; user changes it), but there's no recovery path if a user forgets
  their new password besides asking the admin to reset it again.

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.deps import get_current_user, get_store_dep
from app.llm import get_llm
from app.llm.base import LLMClient
from app.rag import answer_query
from app.store.base import Store
from app.store.models import User

router = APIRouter(prefix="/api/chat", tags=["chat"])


class CreateSessionRequest(BaseModel):
    title: str = "New chat"


class SendMessageRequest(BaseModel):
    message: str


@router.post("/sessions")
def create_session(
    body: CreateSessionRequest, user: User = Depends(get_current_user), store: Store = Depends(get_store_dep)
):
    session = store.create_chat_session(user.id, body.title)
    return {"id": session.id, "title": session.title}


@router.get("/sessions")
def list_sessions(user: User = Depends(get_current_user), store: Store = Depends(get_store_dep)):
    return [
        {"id": s.id, "title": s.title, "summary": s.summary, "created_at": s.created_at}
        for s in store.list_chat_sessions(user.id)
    ]


@router.get("/sessions/{session_id}/messages")
def get_messages(session_id: str, user: User = Depends(get_current_user), store: Store = Depends(get_store_dep)):
    session = store.get_chat_session(session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat session not found")
    return [{"role": m.role, "content": m.content, "created_at": m.created_at} for m in store.get_messages(session_id)]


@router.post("/sessions/{session_id}/messages")
def send_message(
    session_id: str,
    body: SendMessageRequest,
    user: User = Depends(get_current_user),
    store: Store = Depends(get_store_dep),
    llm: LLMClient = Depends(get_llm),
):
    session = store.get_chat_session(session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat session not found")
    if not body.message.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Message is empty")
    reply = answer_query(store, llm, session_id, body.message)
    return {"reply": reply}

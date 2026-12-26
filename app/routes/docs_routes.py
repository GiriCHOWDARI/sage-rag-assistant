from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.deps import get_current_user, get_store_dep
from app.llm import get_llm
from app.llm.base import LLMClient
from app.rag import ingest_document
from app.store.base import Store
from app.store.models import User

router = APIRouter(prefix="/api/documents", tags=["documents"])


class IngestRequest(BaseModel):
    title: str
    text: str


@router.post("")
def upload_document(
    body: IngestRequest,
    user: User = Depends(get_current_user),
    store: Store = Depends(get_store_dep),
    llm: LLMClient = Depends(get_llm),
):
    if not body.text.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Document text is empty")
    document_id = ingest_document(store, llm, user.id, body.title, body.text)
    return {"document_id": document_id}


@router.get("")
def list_documents(user: User = Depends(get_current_user), store: Store = Depends(get_store_dep)):
    return [{"id": d.id, "title": d.title, "created_at": d.created_at} for d in store.list_documents(user.id)]

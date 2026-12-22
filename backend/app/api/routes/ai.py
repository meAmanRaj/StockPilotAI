from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.ai import (
    AiStatusResponse,
    CopilotAskRequest,
    CopilotAskResponse,
    RagSyncResponse,
)
from app.services import rag_service

router = APIRouter(prefix="/ai", tags=["AI Copilot & RAG"])


@router.get(
    "/status",
    response_model=AiStatusResponse,
    summary="Check Gemini & pgvector RAG readiness for the current workspace",
)
def ai_status(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AiStatusResponse:
    return rag_service.get_ai_status(db, current_user.workspace_id)


@router.post(
    "/sync",
    response_model=RagSyncResponse,
    summary="Index workspace PostgreSQL records into pgvector embeddings",
)
def sync_knowledge(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RagSyncResponse:
    return rag_service.sync_workspace_knowledge(db, current_user.workspace_id)


@router.post(
    "/ask",
    response_model=CopilotAskResponse,
    summary="Ask the Gemini + pgvector RAG Copilot about workspace inventory",
)
def ask_copilot(
    payload: CopilotAskRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CopilotAskResponse:
    return rag_service.ask_copilot(
        db=db,
        user=current_user,
        question=payload.question,
        top_k=payload.top_k,
        auto_sync=payload.auto_sync,
    )

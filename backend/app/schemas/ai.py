from typing import List

from pydantic import BaseModel, Field


class RagSourceItem(BaseModel):
    """Retrieved pgvector document chunk cited by the AI Copilot."""

    source_type: str
    source_id: int
    title: str
    similarity_score: float


class CopilotAskRequest(BaseModel):
    """User question for the workspace-scoped Gemini + pgvector Copilot."""

    question: str = Field(..., min_length=2, max_length=1500)
    top_k: int = Field(default=6, ge=1, le=15)
    auto_sync: bool = True


class CopilotAskResponse(BaseModel):
    """Grounded AI Copilot answer with cited pgvector sources."""

    answer: str
    model: str
    embedding_model: str
    synced_documents: int
    sources: List[RagSourceItem]


class RagSyncResponse(BaseModel):
    """Result of indexing workspace PostgreSQL records into pgvector."""

    workspace_id: int
    total_documents: int
    newly_embedded: int
    unchanged: int
    embedding_model: str


class AiStatusResponse(BaseModel):
    """Current AI Copilot and pgvector readiness for the workspace."""

    gemini_configured: bool
    chat_model: str
    embedding_model: str
    indexed_documents: int

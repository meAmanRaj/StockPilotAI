from typing import TYPE_CHECKING, List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.workspace import Workspace


class EmbeddingVector(TypeDecorator):
    """Stores embeddings as pgvector Vector(dim) on PostgreSQL and JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def __init__(self, dimensions: int = 768) -> None:
        super().__init__()
        self.dimensions = dimensions

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(self.dimensions))
        return dialect.type_descriptor(JSON())


class KnowledgeDocument(TimestampMixin, Base):
    """Workspace-scoped RAG document and vector embedding stored in pgvector."""

    __tablename__ = "knowledge_documents"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "source_type",
            "source_id",
            name="uq_knowledge_docs_workspace_source",
        ),
        Index("ix_knowledge_docs_workspace_source_type", "workspace_id", "source_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(48), nullable=False)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(EmbeddingVector(768), nullable=True)

    workspace: Mapped["Workspace"] = relationship()

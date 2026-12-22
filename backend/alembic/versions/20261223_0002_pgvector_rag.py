"""Enable pgvector extension and create knowledge_documents table

Revision ID: 20261223_0002
Revises: 20261223_0001
Create Date: 2026-12-23 03:54:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


revision: str = "20261223_0002"
down_revision: Union[str, None] = "20261223_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    embedding_type = Vector(768) if is_postgres else sa.JSON()

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workspace_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=48), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("embedding", embedding_type, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id",
            "source_type",
            "source_id",
            name="uq_knowledge_docs_workspace_source",
        ),
    )
    op.create_index("ix_knowledge_documents_workspace_id", "knowledge_documents", ["workspace_id"], unique=False)
    op.create_index(
        "ix_knowledge_docs_workspace_source_type",
        "knowledge_documents",
        ["workspace_id", "source_type"],
        unique=False,
    )

    if is_postgres:
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_knowledge_docs_embedding_hnsw "
            "ON knowledge_documents USING hnsw (embedding vector_cosine_ops)"
        )


def downgrade() -> None:
    op.drop_index("ix_knowledge_docs_embedding_hnsw", table_name="knowledge_documents", if_exists=True)
    op.drop_table("knowledge_documents")

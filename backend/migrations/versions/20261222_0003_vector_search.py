"""Add local embedding index and document chunks.

Revision ID: 20261222_0003
Revises: 20261222_0002
Create Date: 2026-12-22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20261222_0003"
down_revision: Union[str, None] = "20261222_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document_revisions",
        sa.Column("indexing_status", sa.String(length=10), server_default="PENDING", nullable=False),
    )
    op.add_column("document_revisions", sa.Column("indexing_error", sa.Text(), nullable=True))
    op.create_check_constraint(
        "indexing_status",
        "document_revisions",
        "indexing_status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("revision_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("section_title", sa.String(length=255), nullable=True),
        sa.Column(
            "metadata",
            sa.JSON().with_variant(JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.CheckConstraint("chunk_index >= 0", name="ck_document_chunk_index_nonnegative"),
        sa.CheckConstraint("page_number > 0", name="ck_document_chunk_page_positive"),
        sa.ForeignKeyConstraint(["revision_id"], ["document_revisions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("revision_id", "chunk_index", name="uq_document_chunk_index"),
    )
    op.create_index(
        "ix_document_chunks_embedding_hnsw",
        "document_chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


def downgrade() -> None:
    op.drop_index("ix_document_chunks_embedding_hnsw", table_name="document_chunks")
    op.drop_table("document_chunks")
    op.drop_constraint("indexing_status", "document_revisions", type_="check")
    op.drop_column("document_revisions", "indexing_error")
    op.drop_column("document_revisions", "indexing_status")

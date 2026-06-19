"""Standard document and vector-chunk models for RAG."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import get_settings
from app.core.database import Base

settings = get_settings()


class StandardStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class StandardCategory(StrEnum):
    NATIONAL = "national"       # 国标 GB
    INDUSTRY = "industry"       # 行标 CJJ, CECS
    LOCAL = "local"             # 地方标准
    REFERENCE = "reference"     # 参考手册/指南


class Standard(Base):
    """A design standard document (e.g. GB 50014-2021)."""

    __tablename__ = "standards"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True,
        comment="标准编号 e.g. GB 50014-2021"
    )
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    category: Mapped[StandardCategory] = mapped_column(
        Enum(StandardCategory, name="standard_category"), nullable=False
    )
    version: Mapped[str] = mapped_column(String(32), default="latest")
    status: Mapped[StandardStatus] = mapped_column(
        Enum(StandardStatus, name="standard_status"), default=StandardStatus.PUBLISHED
    )
    file_path: Mapped[str | None] = mapped_column(
        String(1024), comment="S3/本地路径 to source PDF/DOCX"
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSONB,
        comment="Issuing body, effective date, scope, etc."
    )
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    chunks: Mapped[list["StandardChunk"]] = relationship(
        "StandardChunk", back_populates="standard", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Standard {self.code}: {self.title[:40]}>"


class StandardChunk(Base):
    """A chunk of a standard document with its vector embedding."""

    __tablename__ = "standard_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    standard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standards.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    section_title: Mapped[str | None] = mapped_column(String(512))
    clause_number: Mapped[str | None] = mapped_column(
        String(64), index=True,
        comment="条款号 e.g. 4.2.3"
    )
    is_mandatory: Mapped[bool] = mapped_column(
        default=False, comment="是否为强制性条文"
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dim)
    )
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    standard: Mapped["Standard"] = relationship("Standard", back_populates="chunks")

    def __repr__(self) -> str:
        label = f"{self.clause_number} - " if self.clause_number else ""
        return f"<Chunk {label}{self.content[:60]}...>"

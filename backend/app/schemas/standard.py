"""Standard & RAG schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class StandardCreate(BaseModel):
    code: str = Field(description="标准编号, e.g. GB 50014-2021")
    title: str
    category: str = "national"
    version: str = "latest"
    metadata_: dict | None = Field(default=None, alias="metadata")


class StandardOut(BaseModel):
    id: str
    code: str
    title: str
    category: str
    version: str
    status: str
    chunk_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class StandardChunkOut(BaseModel):
    id: str
    chunk_index: int
    section_title: str | None = None
    clause_number: str | None = None
    is_mandatory: bool = False
    content: str

    model_config = {"from_attributes": True}


# ── RAG ──

class SpecSearchRequest(BaseModel):
    query: str = Field(description="用户的规范查询问题")
    top_k: int = Field(default=8, ge=1, le=20)
    standard_codes: list[str] | None = Field(
        default=None, description="限定检索的标准编号列表，不传则检索全部"
    )
    mandatory_only: bool = Field(default=False, description="仅返回强制性条文")


class Citation(BaseModel):
    """A cited clause from a standard."""
    standard_code: str
    standard_title: str
    clause_number: str | None = None
    section_title: str | None = None
    content: str
    is_mandatory: bool = False
    relevance_score: float = 0.0


class SpecSearchResponse(BaseModel):
    query: str
    answer: str
    citations: list[Citation] = []
    processing_time_ms: float = 0.0


# ── Document Upload ──

class StandardUploadResponse(BaseModel):
    standard_id: str
    code: str
    title: str
    chunks_created: int
    message: str

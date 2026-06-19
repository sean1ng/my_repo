"""Specification / standards routes — CRUD + RAG search."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.standard import Standard, StandardChunk
from app.schemas.standard import (
    StandardCreate,
    StandardOut,
    StandardChunkOut,
    SpecSearchRequest,
    SpecSearchResponse,
    StandardUploadResponse,
)
from app.services.spec_service import SpecService

router = APIRouter(prefix="/api/specs", tags=["specifications"])

# Shared service instance
spec_service = SpecService()


@router.get("/", response_model=list[StandardOut])
async def list_standards(
    category: str | None = None,
    status: str = "published",
    db: AsyncSession = Depends(get_db),
):
    """List all standards, optionally filtered by category."""
    stmt = select(Standard).where(Standard.status == status)
    if category:
        stmt = stmt.where(Standard.category == category)
    stmt = stmt.order_by(Standard.code)
    result = await db.execute(stmt)
    standards = result.scalars().all()
    return [
        StandardOut(
            id=str(s.id),
            code=s.code,
            title=s.title,
            category=str(s.category),
            version=s.version,
            status=str(s.status),
            chunk_count=len(s.chunks) if s.chunks else 0,
            created_at=s.created_at,
        )
        for s in standards
    ]


@router.get("/{standard_id}", response_model=StandardOut)
async def get_standard(standard_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single standard with its chunks."""
    result = await db.execute(
        select(Standard).where(Standard.id == standard_id)
    )
    s = result.scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail="Standard not found")
    return StandardOut(
        id=str(s.id),
        code=s.code,
        title=s.title,
        category=str(s.category),
        version=s.version,
        status=str(s.status),
        chunk_count=len(s.chunks) if s.chunks else 0,
        created_at=s.created_at,
    )


@router.get("/{standard_id}/chunks", response_model=list[StandardChunkOut])
async def list_chunks(standard_id: str, db: AsyncSession = Depends(get_db)):
    """List all chunks of a standard."""
    result = await db.execute(
        select(StandardChunk)
        .where(StandardChunk.standard_id == standard_id)
        .order_by(StandardChunk.chunk_index)
    )
    return result.scalars().all()


@router.post("/", response_model=StandardCreate, status_code=201)
async def create_standard(
    payload: StandardCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new standard entry (metadata only, no chunks yet)."""
    std = Standard(
        code=payload.code,
        title=payload.title,
        category=payload.category,
        version=payload.version,
        uploaded_by=current_user.id,
    )
    db.add(std)
    await db.flush()
    await db.refresh(std)
    return std


@router.post("/upload", response_model=StandardUploadResponse)
async def upload_standard_document(
    file: UploadFile = File(...),
    standard_code: str = "",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a standard document (PDF/DOCX/TXT), parse it into chunks,
    compute embeddings, and store everything.
    """
    if not standard_code:
        raise HTTPException(status_code=400, detail="standard_code is required")

    content_bytes = await file.read()
    result = await spec_service.ingest_document(
        db=db,
        filename=file.filename or "unknown",
        content=content_bytes,
        standard_code=standard_code,
        uploaded_by=current_user.id,
    )
    return result


@router.post("/search", response_model=SpecSearchResponse)
async def search_specifications(
    payload: SpecSearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Hybrid search across standards — vector similarity + keyword + exact clause match.
    Returns an AI-generated answer with citations.
    """
    return await spec_service.search(db=db, request=payload)

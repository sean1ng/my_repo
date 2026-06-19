"""
Specification service — document parsing, chunking, embedding, hybrid search.

Chunking strategy for Chinese drainage design standards:
1. Split by clause number (e.g., "4.2.3", "4.2", "附录A")
2. Tables stay intact within their clause
3. Mandatory clauses (黑体字条文) are flagged
"""

from __future__ import annotations

import io
import re
import time
from uuid import UUID, uuid4

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.standard import Standard, StandardChunk
from app.schemas.standard import (
    Citation,
    SpecSearchRequest,
    SpecSearchResponse,
    StandardUploadResponse,
)
from app.services.embedding import embed_texts

settings = get_settings()

# ── Clause-level splitter ──

# Matches Chinese standard clause numbers: "4.2.3", "4.2", "附录A", "表3.2.1"
CLAUSE_PATTERN = re.compile(
    r"(?:^|\n)(?:\d+(?:\.\d+){1,3}|附录[A-Z]|表\d+(?:\.\d+)*)\s+"
)

MANDATORY_KEYWORDS = ["强制性条文", "必须严格执行", "强制性规定"]


class SpecService:
    """Handles standard document ingestion and hybrid search."""

    # ── Document Ingestion ──

    async def ingest_document(
        self,
        db: AsyncSession,
        filename: str,
        content: bytes,
        standard_code: str,
        uploaded_by: UUID,
    ) -> StandardUploadResponse:
        """Parse a PDF/DOCX/TXT file, chunk it, embed each chunk, store."""

        # 1. Extract text based on file type
        text_content = self._extract_text(filename, content)
        if not text_content.strip():
            raise ValueError("Could not extract text from document")

        # 2. Find or create Standard record
        result = await db.execute(
            select(Standard).where(Standard.code == standard_code)
        )
        standard = result.scalar_one_or_none()
        if standard is None:
            # Derive title from first heading-like line
            lines = text_content.strip().split("\n")
            title = lines[0].strip() if lines else standard_code
            standard = Standard(
                code=standard_code,
                title=title[:512],
                uploaded_by=uploaded_by,
            )
            db.add(standard)
            await db.flush()
            await db.refresh(standard)
        else:
            # Delete existing chunks before re-ingesting
            await db.execute(
                text(
                    "DELETE FROM standard_chunks WHERE standard_id = :sid"
                ).bindparams(sid=standard.id)
            )

        # 3. Chunk by clause boundaries
        chunks = self._split_by_clause(text_content)

        # 4. Batch-embed chunks
        chunk_texts = [c["content"] for c in chunks]
        embeddings = await embed_texts(chunk_texts)

        # 5. Store chunks
        db_chunks = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            db_chunks.append(
                StandardChunk(
                    standard_id=standard.id,
                    chunk_index=i,
                    section_title=chunk.get("section_title"),
                    clause_number=chunk.get("clause_number"),
                    is_mandatory=chunk.get("is_mandatory", False),
                    content=chunk["content"],
                    embedding=embedding,
                )
            )
        db.add_all(db_chunks)
        await db.flush()

        return StandardUploadResponse(
            standard_id=str(standard.id),
            code=standard.code,
            title=standard.title,
            chunks_created=len(db_chunks),
            message=f"Ingested {filename}: {len(db_chunks)} chunks created",
        )

    def _extract_text(self, filename: str, content: bytes) -> str:
        """Extract plain text from PDF, DOCX, or TXT."""
        lower = filename.lower()
        if lower.endswith(".pdf"):
            import fitz  # pymupdf
            doc = fitz.open(stream=content, filetype="pdf")
            pages = [page.get_text() for page in doc]
            doc.close()
            return "\n\n".join(pages)
        elif lower.endswith(".docx"):
            from docx import Document
            doc = Document(io.BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs)
        elif lower.endswith(".txt") or lower.endswith(".md"):
            return content.decode("utf-8", errors="replace")
        else:
            raise ValueError(f"Unsupported file type: {filename}")

    def _split_by_clause(self, text: str) -> list[dict]:
        """
        Split standard text into clause-level chunks.

        Strategy:
        1. Find all clause-number boundaries
        2. Split on those boundaries
        3. Each chunk = the clause heading + body until next clause
        4. For very long clauses (> chunk_size*2 char), sub-split by paragraph
        """
        # Find all split points
        matches = list(CLAUSE_PATTERN.finditer(text))
        if not matches:
            # Fallback: split by double newline
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            return [
                {"content": p, "section_title": None, "clause_number": None, "is_mandatory": False}
                for p in paragraphs
            ]

        chunks = []
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            raw = text[start:end].strip()
            if not raw:
                continue

            # Extract clause number
            clause_num = match.group().strip()

            # Check if mandatory
            is_mandatory = any(kw in raw for kw in MANDATORY_KEYWORDS)

            # For long clauses, sub-split at paragraph boundaries
            if len(raw) > settings.chunk_size * 2:
                sub_chunks = self._split_long_clause(raw, clause_num, is_mandatory)
                chunks.extend(sub_chunks)
            else:
                chunks.append({
                    "content": raw,
                    "section_title": None,
                    "clause_number": clause_num,
                    "is_mandatory": is_mandatory,
                })

        return chunks

    def _split_long_clause(
        self, text: str, clause_number: str, is_mandatory: bool
    ) -> list[dict]:
        """Sub-split an overly long clause at paragraph boundaries."""
        paragraphs = text.split("\n")
        sub_chunks = []
        buffer = ""
        for para in paragraphs:
            if len(buffer) + len(para) < settings.chunk_size * 1.5:
                buffer += "\n" + para if buffer else para
            else:
                if buffer:
                    sub_chunks.append({
                        "content": buffer.strip(),
                        "section_title": None,
                        "clause_number": clause_number,
                        "is_mandatory": is_mandatory,
                    })
                buffer = para
        if buffer:
            sub_chunks.append({
                "content": buffer.strip(),
                "section_title": None,
                "clause_number": clause_number,
                "is_mandatory": is_mandatory,
            })
        return sub_chunks or [
            {"content": text, "section_title": None, "clause_number": clause_number, "is_mandatory": is_mandatory}
        ]

    # ── Hybrid Search ──

    async def search(
        self, db: AsyncSession, request: SpecSearchRequest
    ) -> SpecSearchResponse:
        """Hybrid search: vector similarity + keyword + exact clause match → RRF fusion."""

        t0 = time.time()

        # 1. Get query embedding
        query_embedding = (await embed_texts([request.query]))[0]

        # 2. Vector similarity search via pgvector
        vector_results = await self._vector_search(
            db, query_embedding, request.top_k, request.standard_codes, request.mandatory_only
        )

        # 3. (Optional) Full-text search — placeholder for zhparser
        # fts_results = await self._fts_search(db, request.query, request.top_k)

        # 4. Assemble citations
        citations = []
        for chunk, score in vector_results:
            citations.append(
                Citation(
                    standard_code=chunk.standard.code if chunk.standard else "",
                    standard_title=chunk.standard.title if chunk.standard else "",
                    clause_number=chunk.clause_number,
                    section_title=chunk.section_title,
                    content=chunk.content,
                    is_mandatory=chunk.is_mandatory,
                    relevance_score=round(score, 4),
                )
            )

        # 5. Generate answer with LLM (delegated to ai_service in production;
        #    here we build a structured answer from top citations)
        answer = self._build_answer_from_citations(request.query, citations)

        elapsed = (time.time() - t0) * 1000
        return SpecSearchResponse(
            query=request.query,
            answer=answer,
            citations=citations,
            processing_time_ms=round(elapsed, 1),
        )

    async def _vector_search(
        self,
        db: AsyncSession,
        query_embedding: list[float],
        top_k: int,
        standard_codes: list[str] | None,
        mandatory_only: bool,
    ) -> list[tuple[StandardChunk, float]]:
        """Cosine similarity search on pgvector."""

        # Build the query
        stmt = (
            select(StandardChunk, StandardChunk.embedding.cosine_distance(query_embedding).label("distance"))
            .join(Standard, StandardChunk.standard_id == Standard.id)
        )

        filters = [Standard.status == "published"]
        if standard_codes:
            filters.append(Standard.code.in_(standard_codes))
        if mandatory_only:
            filters.append(StandardChunk.is_mandatory == True)

        stmt = stmt.where(*filters).order_by("distance").limit(top_k)

        result = await db.execute(stmt)
        rows = result.all()  # [(StandardChunk, distance), ...]

        return [(row[0], 1.0 - float(row[1])) for row in rows]  # convert distance → similarity

    def _build_answer_from_citations(
        self, query: str, citations: list[Citation]
    ) -> str:
        """Fallback: build answer from citations without LLM.
        In production, this delegates to Claude via ai_service.
        """
        if not citations:
            return "未找到相关规范条文。请尝试调整查询关键词或确认规范已入库。"

        lines = ["根据相关规范，检索到以下条文：\n"]
        for i, cit in enumerate(citations[:5], 1):
            label = f"【{cit.standard_code}】"
            if cit.clause_number:
                label += f" 第{cit.clause_number}条"
            if cit.is_mandatory:
                label += " [强制性]"
            lines.append(f"{i}. {label}\n   {cit.content[:300]}\n")

        return "\n".join(lines)


# Singleton
spec_service = SpecService()

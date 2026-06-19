"""Embedding service — calls local bge-large-zh or OpenAI-compatible API."""

from __future__ import annotations

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

settings = get_settings()

# Lazy client
_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=30.0)
    return _client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
async def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Get embeddings for a batch of texts.
    Uses OpenAI-compatible /v1/embeddings endpoint (works with local vLLM/Ollama proxies).
    """
    client = _get_client()
    resp = await client.post(
        f"{settings.embedding_api_url.rstrip('/')}/v1/embeddings",
        json={
            "model": "bge-large-zh-v1.5",
            "input": texts,
        },
    )
    resp.raise_for_status()
    data: dict[str, Any] = resp.json()
    # Sort by index to preserve order
    items = sorted(data["data"], key=lambda x: x["index"])
    return [item["embedding"] for item in items]


async def embed_text(text: str) -> list[float]:
    """Get embedding for a single text."""
    results = await embed_texts([text])
    return results[0]

"""AI chat routes — streaming and non-streaming endpoints."""

from __future__ import annotations

import json
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.conversation import Conversation, ContextType
from app.schemas.ai import (
    ChatMessage,
    ChatRequest,
    ConversationDetail,
    ConversationOut,
)
from app.services.ai_service import ai_service

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's conversation history."""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    )
    convos = result.scalars().all()
    return [
        ConversationOut(
            id=str(c.id),
            title=c.title,
            context_type=str(c.context_type) if c.context_type else "general",
            message_count=c.message_count(),
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in convos
    ]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single conversation with all messages."""
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
    )
    convo = result.scalar_one_or_none()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = [
        ChatMessage(role=m["role"], content=m["content"], citations=m.get("citations"))
        for m in (convo.messages or [])
    ]
    return ConversationDetail(
        id=str(convo.id),
        title=convo.title,
        context_type=str(convo.context_type) if convo.context_type else "general",
        messages=messages,
        created_at=convo.created_at,
        updated_at=convo.updated_at,
    )


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Non-streaming chat — returns full response."""
    # Load conversation history
    history = []
    convo = None
    if payload.conversation_id:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == current_user.id,
            )
        )
        convo = result.scalar_one_or_none()
        if convo:
            history = convo.messages or []

    # Get AI response
    resp = await ai_service.chat(payload, history)

    # Persist conversation
    new_messages = [
        {"role": "user", "content": payload.message},
        {
            "role": "assistant",
            "content": resp["content"],
            "citations": resp.get("citations"),
        },
    ]
    all_messages = (history + new_messages) if history else new_messages

    if convo:
        convo.messages = all_messages
    else:
        # Auto-generate title from first user message
        title = payload.message[:60] + ("..." if len(payload.message) > 60 else "")
        convo = Conversation(
            user_id=current_user.id,
            project_id=payload.project_id,
            title=title,
            context_type=ContextType(payload.context_type),
            messages=all_messages,
        )
        db.add(convo)

    await db.flush()
    await db.refresh(convo)

    return {
        "conversation_id": str(convo.id),
        "content": resp["content"],
        "citations": resp.get("citations", []),
        "model": resp.get("model"),
        "usage": resp.get("usage"),
    }


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Streaming chat via SSE."""
    # Load history
    history = []
    if payload.conversation_id:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == current_user.id,
            )
        )
        convo = result.scalar_one_or_none()
        if convo:
            history = convo.messages or []

    # Save user message immediately (fire-and-forget style — full persist after stream)
    # In production you'd persist after the stream completes via a callback.

    async def event_generator():
        full_text = ""
        async for event_str in ai_service.chat_stream(payload, history):
            # Parse to extract text for persistence
            if event_str.startswith("data: "):
                try:
                    data = json.loads(event_str[6:])
                    if data.get("type") == "token":
                        full_text += data.get("text", "")
                except json.JSONDecodeError:
                    pass
            yield event_str

        # Persist after stream completes
        new_messages = [
            {"role": "user", "content": payload.message},
            {"role": "assistant", "content": full_text, "citations": []},
        ]
        all_messages = (history + new_messages) if history else new_messages

        async with async_session_factory() as session:
            if payload.conversation_id:
                result = await session.execute(
                    select(Conversation).where(
                        Conversation.id == payload.conversation_id
                    )
                )
                convo = result.scalar_one_or_none()
                if convo:
                    convo.messages = all_messages
                    await session.commit()
            else:
                title = payload.message[:60] + ("..." if len(payload.message) > 60 else "")
                convo = Conversation(
                    user_id=current_user.id,
                    project_id=payload.project_id,
                    title=title,
                    context_type=ContextType(payload.context_type),
                    messages=all_messages,
                )
                session.add(convo)
                await session.commit()

    from app.core.database import async_session_factory
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

"""AI chat schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(description="user | assistant | system")
    content: str
    citations: list[dict] | None = None


class ChatRequest(BaseModel):
    conversation_id: str | None = Field(
        default=None, description="已有对话ID，不传则创建新对话"
    )
    project_id: str | None = Field(
        default=None, description="关联的项目ID"
    )
    message: str = Field(min_length=1)
    context_type: str = Field(
        default="general",
        description="general | spec_query | design_advice | drawing_review"
    )
    stream: bool = Field(default=True)


class ConversationOut(BaseModel):
    id: str
    title: str | None = None
    context_type: str
    message_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(BaseModel):
    id: str
    title: str | None = None
    context_type: str
    messages: list[ChatMessage] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

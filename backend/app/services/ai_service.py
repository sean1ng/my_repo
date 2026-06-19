"""
AI service — Anthropic Claude integration with tool-use for RAG-backed answers.

Supports:
- General drainage design Q&A
- Specification-aware responses (with citations)
- Design parameter recommendations
- Drawing review (multi-modal with image input)
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from anthropic import AsyncAnthropic, APIStatusError

from app.core.config import get_settings
from app.schemas.ai import ChatMessage, ChatRequest

settings = get_settings()

# System prompt templates by context type
SYSTEM_PROMPTS: dict[str, str] = {
    "general": (
        "你是一个给排水设计AI助手，专注于室外排水工程设计。\n"
        "你可以帮助用户：\n"
        "- 查询给排水设计规范（GB 50014、CJJ系列等）\n"
        "- 解答排水系统设计问题\n"
        "- 提供设计参数建议\n"
        "- 审核设计方案\n\n"
        "回答要求：\n"
        "1. 引用规范时必须给出标准编号和条款号\n"
        "2. 计算类问题给出计算过程和公式\n"
        "3. 不确定的内容明确说明"
    ),
    "spec_query": (
        "你是一个排水设计规范查询专家。用户的每个问题都需要你查找相关规范条文来回答。\n"
        "回答时必须：\n"
        "1. 引用具体的标准编号和条款号\n"
        "2. 区分强制性条文和推荐性条文\n"
        "3. 如果有多个相关规范，指出优先级\n"
        "4. 说明条文的适用条件"
    ),
    "design_advice": (
        "你是一个排水设计顾问。根据用户提供的项目参数，推荐合理的设计方案和参数。\n"
        "回答时必须：\n"
        "1. 基于规范要求给出参数范围\n"
        "2. 考虑工程经济性和施工可行性\n"
        "3. 指出设计中的关键控制因素\n"
        "4. 给出多个可选方案并比较优劣"
    ),
    "drawing_review": (
        "你是一个排水图纸审核专家。审核用户上传的图纸是否满足规范要求。\n"
        "检查要点：\n"
        "1. 管径、坡度、埋深是否满足最小要求\n"
        "2. 检查井间距是否合规\n"
        "3. 管道连接方式是否正确\n"
        "4. 雨水口布置是否合理\n"
        "5. 标注是否完整规范"
    ),
}

# Tool definitions for Claude
TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_standards",
        "description": "搜索给排水设计规范数据库，获取相关条文内容和引用信息。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "自然语言查询，如'雨水管最小管径要求'",
                },
                "standard_codes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "限定检索的标准编号列表，如['GB 50014-2021']，不传则检索全部",
                },
                "mandatory_only": {
                    "type": "boolean",
                    "description": "是否仅返回强制性条文",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "hydraulic_calculate",
        "description": "执行排水管道水力计算，根据流量、坡度等参数计算管径、流速、充满度等。",
        "input_schema": {
            "type": "object",
            "properties": {
                "flow_rate": {
                    "type": "number",
                    "description": "设计流量 (L/s)",
                },
                "slope": {
                    "type": "number",
                    "description": "管道坡度",
                },
                "roughness": {
                    "type": "number",
                    "description": "粗糙系数n，默认混凝土管0.014",
                    "default": 0.014,
                },
                "pipe_material": {
                    "type": "string",
                    "description": "管材: concrete / HDPE / steel / PVC",
                    "enum": ["concrete", "HDPE", "steel", "PVC"],
                },
            },
            "required": ["flow_rate", "slope"],
        },
    },
]


class AIService:
    """Manages Claude API calls with tool-use capabilities."""

    def _get_client(self) -> AsyncAnthropic:
        return AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def chat(
        self,
        request: ChatRequest,
        history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Non-streaming chat — returns full response with tool calls resolved."""

        client = self._get_client()
        system_prompt = SYSTEM_PROMPTS.get(request.context_type, SYSTEM_PROMPTS["general"])

        messages = self._build_messages(request, history)

        response = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=4096,
            system=system_prompt,
            messages=messages,
            tools=TOOLS,
        )

        # Resolve tool calls if any
        final_text, citations = await self._resolve_tool_calls(client, response, system_prompt)

        return {
            "content": final_text,
            "citations": citations,
            "model": response.model,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        }

    async def chat_stream(
        self,
        request: ChatRequest,
        history: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[str]:
        """SSE streaming chat — yields JSON chunks for each token/event."""

        client = self._get_client()
        system_prompt = SYSTEM_PROMPTS.get(request.context_type, SYSTEM_PROMPTS["general"])
        messages = self._build_messages(request, history)

        try:
            async with client.messages.stream(
                model=settings.anthropic_model,
                max_tokens=4096,
                system=system_prompt,
                messages=messages,
                tools=TOOLS,
            ) as stream:
                async for event in stream:
                    if event.type == "content_block_delta":
                        if event.delta.type == "text_delta":
                            yield self._sse_event("token", {"text": event.delta.text})
                    elif event.type == "message_stop":
                        yield self._sse_event("done", {"stop_reason": "end_turn"})
        except APIStatusError as e:
            yield self._sse_event("error", {"message": str(e), "status": e.status_code})

    def _build_messages(
        self,
        request: ChatRequest,
        history: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        """Build Claude-compatible messages list."""
        messages = []
        if history:
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": request.message})
        return messages

    async def _resolve_tool_calls(
        self,
        client: AsyncAnthropic,
        response: Any,
        system_prompt: str,
    ) -> tuple[str, list[dict]]:
        """Execute tool calls requested by Claude and return final text."""
        # Check if response contains tool_use blocks
        tool_blocks = [
            b for b in response.content if hasattr(b, "type") and b.type == "tool_use"
        ]
        if not tool_blocks:
            text_blocks = [b.text for b in response.content if b.type == "text"]
            return "".join(text_blocks), []

        # Execute each tool
        tool_results = []
        for block in tool_blocks:
            result = await self._execute_tool(block.name, block.input or {})
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

        # Send tool results back for final response
        follow_up = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": response.content},
                {"role": "user", "content": tool_results},
            ],
        )
        text_blocks = [b.text for b in follow_up.content if b.type == "text"]
        return "".join(text_blocks), []

    async def _execute_tool(self, name: str, inputs: dict) -> dict:
        """Execute a tool call locally."""
        if name == "search_standards":
            # This would call spec_service.search() in a real implementation
            # For the skeleton, return placeholder
            return {
                "status": "ok",
                "citations": [],
                "message": f"Search for '{inputs.get('query')}' — RAG pipeline will be called here",
            }
        elif name == "hydraulic_calculate":
            return await self._hydraulic_calc(inputs)
        return {"error": f"Unknown tool: {name}"}

    async def _hydraulic_calc(self, inputs: dict) -> dict:
        """Simplified Manning equation calculation for circular pipes."""
        Q = inputs.get("flow_rate", 0)  # L/s
        S = inputs.get("slope", 0.003)
        n = inputs.get("roughness", 0.014)

        # Simplified: find diameter for full-flow using Manning
        # Q_full = (π/4) * D^2 * (1/n) * (D/4)^(2/3) * S^(1/2)
        # Solve iteratively for D
        Q_m3s = Q / 1000.0
        best_d = 0.3  # start from 300mm

        for d_cm in range(30, 300, 1):  # 300mm to 3000mm
            D = d_cm / 100.0
            Q_calc = (3.1416 / 4) * D**2 * (1 / n) * (D / 4) ** (2 / 3) * S**0.5
            if Q_calc >= Q_m3s:
                best_d = D
                break

        return {
            "pipe_diameter_mm": round(best_d * 1000),
            "flow_rate_Ls": Q,
            "slope": S,
            "roughness": n,
            "method": "Manning equation (full flow approximation)",
            "note": "此为简化计算，实际设计需考虑充满度、流速校核等，应采用SWMM精确模拟",
        }

    def _sse_event(self, event_type: str, data: dict) -> str:
        """Format a Server-Sent Event."""
        payload = json.dumps({"type": event_type, **data}, ensure_ascii=False)
        return f"data: {payload}\n\n"


# Singleton
ai_service = AIService()

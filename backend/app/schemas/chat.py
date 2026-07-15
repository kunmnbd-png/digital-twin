"""
AI 对话相关 Pydantic Schemas
"""

from datetime import datetime
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """用户发送消息"""
    session_id: str | None = Field(default=None, description="会话ID，不传则创建新会话")
    message: str = Field(..., min_length=1, max_length=5000, examples=["当前有哪些设备在线？"])


class ChatResponse(BaseModel):
    """AI 回复"""
    session_id: str
    reply: str
    token_usage: dict = Field(default_factory=dict, description="token 使用情况：prompt_tokens, completion_tokens")
    created_at: datetime


class ChatSessionResponse(BaseModel):
    model_config = {"from_attributes": True}

    session_id: str
    title: str
    total_tokens: int
    created_at: datetime
    updated_at: datetime


class ChatSessionListResponse(BaseModel):
    items: list[ChatSessionResponse]
    total: int


class ChatHistoryResponse(BaseModel):
    """对话历史消息"""
    role: str
    content: str
    token_count: int
    created_at: datetime

"""
AI 对话 API
基于 DeepSeek 的智能对话，含对话历史持久化
MVP 版本：基础对话 + 历史存储（压缩策略在 v0.2 实现）
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import get_deepseek_settings
from app.models import ChatSession, ChatMessage, ChatRole
from app.schemas.chat import (
    ChatRequest, ChatResponse,
    ChatSessionResponse, ChatSessionListResponse, ChatHistoryResponse,
)
from app.services.deepseek_client import DeepSeekClient

router = APIRouter()


@router.post("/send", response_model=ChatResponse)
async def send_message(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    """发送消息并获取 AI 回复"""
    settings = get_deepseek_settings()

    # 获取或创建会话
    session_id = payload.session_id or str(uuid.uuid4())
    result = await db.execute(select(ChatSession).where(ChatSession.session_id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        session = ChatSession(session_id=session_id, title=payload.message[:50])
        db.add(session)
        await db.flush()

    # 保存用户消息
    user_msg = ChatMessage(
        session_id=session_id,
        role=ChatRole.USER,
        content=payload.message,
        token_count=0,  # 后续由 tiktoken 计算
    )
    db.add(user_msg)
    await db.flush()

    # 构建上下文（MVP：取最近 N 条消息，不压缩）
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(settings.SLIDING_WINDOW_SIZE * 2)
    )
    history = list(reversed(history_result.scalars().all()))

    # 调用 DeepSeek
    client = DeepSeekClient(settings)
    reply, token_usage = await client.chat(
        messages=history,
        user_message=payload.message,
    )

    # 保存 AI 回复
    assistant_msg = ChatMessage(
        session_id=session_id,
        role=ChatRole.ASSISTANT,
        content=reply,
        token_count=token_usage.get("completion_tokens", 0),
    )
    db.add(assistant_msg)

    # 更新会话 token 总数
    session.total_tokens += token_usage.get("total_tokens", 0)
    await db.flush()

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        token_usage=token_usage,
        created_at=datetime.now(timezone.utc),
    )


@router.get("/sessions", response_model=ChatSessionListResponse)
async def list_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """获取对话会话列表"""
    total = (await db.execute(select(func.count()).select_from(ChatSession))).scalar() or 0
    result = await db.execute(
        select(ChatSession).order_by(ChatSession.updated_at.desc()).offset(skip).limit(limit)
    )
    sessions = result.scalars().all()
    return ChatSessionListResponse(
        items=[ChatSessionResponse.model_validate(s) for s in sessions],
        total=total,
    )


@router.get("/sessions/{session_id}", response_model=list[ChatHistoryResponse])
async def get_chat_history(session_id: str, db: AsyncSession = Depends(get_db)):
    """获取某会话的对话历史"""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
    )
    messages = result.scalars().all()
    if not messages:
        raise HTTPException(status_code=404, detail="会话不存在")
    return [
        ChatHistoryResponse(
            role=m.role.value,
            content=m.content,
            token_count=m.token_count,
            created_at=m.created_at,
        )
        for m in messages
    ]


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    """删除对话会话（级联删除消息）"""
    result = await db.execute(select(ChatSession).where(ChatSession.session_id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    await db.delete(session)

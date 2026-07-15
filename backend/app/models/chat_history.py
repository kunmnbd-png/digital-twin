"""
对话历史模型 (chat_history)
存储 AI 对话记录，支持对话压缩和上下文管理
"""

import enum
from datetime import datetime

from sqlalchemy import String, DateTime, Integer, Text, ForeignKey, func, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ChatRole(str, enum.Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class ChatSession(Base):
    """对话会话（多条消息属于同一会话）"""
    __tablename__ = "chat_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="会话唯一标识")
    title: Mapped[str] = mapped_column(String(200), default="新对话", comment="会话标题")
    context_summary: Mapped[str | None] = mapped_column(Text, default=None, comment="压缩后的历史摘要")
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, comment="累计消耗 token 数")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class ChatMessage(Base):
    """单条对话消息"""
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("chat_sessions.session_id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[ChatRole] = mapped_column(SAEnum(ChatRole), nullable=False, comment="消息角色")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="消息内容")
    token_count: Mapped[int] = mapped_column(Integer, default=0, comment="本条消息 token 数")
    is_compressed: Mapped[bool] = mapped_column(default=False, comment="是否已被压缩（摘要替代）")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<ChatMessage(session='{self.session_id}', role={self.role.value}, tokens={self.token_count})>"

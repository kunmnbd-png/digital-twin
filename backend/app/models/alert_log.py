"""
告警记录模型 (alert_logs)
存储每次告警触发的详情、AI 建议和处理状态
"""

import enum
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, Integer, func, Enum as SAEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AlertStatus(str, enum.Enum):
    TRIGGERED = "triggered"    # 已触发，待处理
    ACKNOWLEDGED = "acknowledged"  # 已确认
    RESOLVED = "resolved"      # 已解决
    IGNORED = "ignored"        # 已忽略（误报）


class AlertLog(Base):
    __tablename__ = "alert_logs"
    __table_args__ = (
        # 便于检索相似告警（同设备同指标的历史记录）
        # 注意：SQLAlchemy Index 不直接支持 PostgreSQL 的 "with" 语法，此处仅建普通索引
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    rule_id: Mapped[int] = mapped_column(ForeignKey("alert_rules.id", ondelete="SET NULL"), nullable=True)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="触发告警的指标")
    triggered_value: Mapped[float] = mapped_column(Float, nullable=False, comment="触发时的实际值")
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False, comment="规则阈值")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, comment="严重等级（复制自规则）")
    status: Mapped[AlertStatus] = mapped_column(
        SAEnum(AlertStatus), default=AlertStatus.TRIGGERED, nullable=False, comment="处理状态"
    )
    ai_suggestion: Mapped[str | None] = mapped_column(Text, default=None, comment="AI 生成的处理建议")
    ai_source: Mapped[str | None] = mapped_column(
        String(20), default=None, comment="AI 建议来源：history / search / direct"
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, default=None, comment="人工处理备注")
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, comment="告警触发时间"
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None, comment="解决时间"
    )

    # 关系
    device: Mapped["Device"] = relationship(back_populates="alert_logs")

    def __repr__(self) -> str:
        return f"<AlertLog(id={self.id}, metric='{self.metric_name}', status={self.status.value})>"

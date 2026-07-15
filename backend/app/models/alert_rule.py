"""
告警规则模型 (alert_rules)
定义设备指标的告警阈值和触发条件（硬编码规则引擎，非 LLM 判定）
"""

import enum
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, Integer, func, Enum as SAEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RuleSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class RuleOperator(str, enum.Enum):
    GT = "gt"          # value > threshold
    LT = "lt"          # value < threshold
    GTE = "gte"        # value >= threshold
    LTE = "lte"        # value <= threshold
    EQ = "eq"          # value == threshold
    TREND_UP = "trend_up"    # 连续 N 次上升
    TREND_DOWN = "trend_down"  # 连续 N 次下降


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="监控指标名称")
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False, comment="规则名称")
    operator: Mapped[RuleOperator] = mapped_column(SAEnum(RuleOperator), nullable=False, comment="比较运算符")
    threshold: Mapped[float] = mapped_column(Float, nullable=False, comment="阈值")
    severity: Mapped[RuleSeverity] = mapped_column(
        SAEnum(RuleSeverity), default=RuleSeverity.WARNING, nullable=False, comment="严重等级"
    )
    trend_count: Mapped[int] = mapped_column(Integer, default=5, comment="趋势检测连续次数（trend_up/trend_down 时使用）")
    description: Mapped[str] = mapped_column(Text, default="", comment="规则说明")
    is_active: Mapped[bool] = mapped_column(default=True, comment="是否启用")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # 关系
    device: Mapped["Device"] = relationship(back_populates="alert_rules")

    def __repr__(self) -> str:
        return f"<AlertRule(id={self.id}, rule='{self.rule_name}', severity={self.severity.value})>"

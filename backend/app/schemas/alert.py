"""
告警相关 Pydantic Schemas
"""

from datetime import datetime
from pydantic import BaseModel, Field


# --- 告警规则 ---

class AlertRuleCreate(BaseModel):
    device_id: int
    metric_name: str = Field(..., max_length=100, examples=["temperature"])
    rule_name: str = Field(..., max_length=200, examples=["温度过高告警"])
    operator: str = Field(..., examples=["gt"])
    threshold: float = Field(..., examples=[80.0])
    severity: str = Field(default="warning", examples=["warning"])
    trend_count: int = Field(default=5, ge=2, le=20)
    description: str = Field(default="")


class AlertRuleResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    device_id: int
    metric_name: str
    rule_name: str
    operator: str
    threshold: float
    severity: str
    trend_count: int
    description: str
    is_active: bool
    created_at: datetime


# --- 告警记录 ---

class AlertLogResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    device_id: int
    rule_id: int | None
    metric_name: str
    triggered_value: float
    threshold_value: float
    severity: str
    status: str
    ai_suggestion: str | None
    ai_source: str | None
    resolution_note: str | None
    triggered_at: datetime
    resolved_at: datetime | None


class AlertLogListResponse(BaseModel):
    items: list[AlertLogResponse]
    total: int


class AlertResolve(BaseModel):
    """人工处理告警"""
    status: str = Field(..., examples=["resolved"], description="resolved | acknowledged | ignored")
    resolution_note: str = Field(default="", max_length=1000, examples=["已重启设备，温度恢复正常"])

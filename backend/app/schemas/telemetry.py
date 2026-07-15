"""
遥测数据相关 Pydantic Schemas
"""

from datetime import datetime
from pydantic import BaseModel, Field


class TelemetryReport(BaseModel):
    """设备上报遥测数据"""
    device_id: int
    metric_name: str = Field(..., max_length=100, examples=["temperature"])
    value: float = Field(..., examples=[75.3])
    unit: str = Field(default="", max_length=20, examples=["°C"])
    timestamp: datetime | None = Field(default=None, description="采集时间，不传则使用服务器时间")


class TelemetryBatchReport(BaseModel):
    """批量上报遥测数据"""
    device_id: int
    data_points: list[TelemetryReport] = Field(..., min_length=1, max_length=100)


class TelemetryResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    device_id: int
    metric_name: str
    value: float
    unit: str
    timestamp: datetime


class TelemetryQuery(BaseModel):
    """遥测数据查询参数"""
    device_id: int | None = None
    metric_name: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    limit: int = Field(default=100, ge=1, le=1000)

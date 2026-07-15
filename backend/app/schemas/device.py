"""
设备相关 Pydantic Schemas
用于 API 请求/响应数据验证
"""

from datetime import datetime
from pydantic import BaseModel, Field


# --- 请求 Schemas ---

class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["温度传感器-A01"])
    device_type: str = Field(..., max_length=50, examples=["sensor"])
    location: str = Field(default="", max_length=200, examples=["3号车间北侧"])
    metadata_json: dict | None = Field(default=None, examples=[{"manufacturer": "Honeywell"}])


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    device_type: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=200)
    status: str | None = Field(default=None, examples=["online"])
    metadata_json: dict | None = None


# --- 响应 Schemas ---

class DeviceResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    device_type: str
    location: str
    status: str
    metadata_json: dict | None
    created_at: datetime
    updated_at: datetime


class DeviceListResponse(BaseModel):
    items: list[DeviceResponse]
    total: int

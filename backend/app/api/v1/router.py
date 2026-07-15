"""
API v1 路由统一注册
"""

from fastapi import APIRouter

from app.api.v1.devices import router as devices_router
from app.api.v1.telemetry import router as telemetry_router
from app.api.v1.chat import router as chat_router
from app.api.v1.alerts import router as alerts_router

api_v1_router = APIRouter()

api_v1_router.include_router(devices_router, prefix="/devices", tags=["设备管理"])
api_v1_router.include_router(telemetry_router, prefix="/telemetry", tags=["遥测数据"])
api_v1_router.include_router(chat_router, prefix="/chat", tags=["AI 对话"])
api_v1_router.include_router(alerts_router, prefix="/alerts", tags=["告警管理"])

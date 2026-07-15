"""
遥测数据 API
设备数据上报、查询、WebSocket 实时推送
"""

import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, async_session_factory
from app.models import DataPoint, Device
from app.schemas.telemetry import TelemetryReport, TelemetryResponse

router = APIRouter()

# WebSocket 连接管理器（单进程版本，后续可扩展为 Redis Pub/Sub）
connected_clients: set[WebSocket] = set()


@router.post("/", response_model=TelemetryResponse, status_code=201)
async def report_telemetry(payload: TelemetryReport, db: AsyncSession = Depends(get_db)):
    """单条遥测数据上报"""
    # 验证设备存在
    result = await db.execute(select(Device).where(Device.id == payload.device_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="设备不存在")

    data_point = DataPoint(
        device_id=payload.device_id,
        metric_name=payload.metric_name,
        value=payload.value,
        unit=payload.unit,
        timestamp=payload.timestamp or datetime.now(timezone.utc),
    )
    db.add(data_point)
    await db.flush()
    await db.refresh(data_point)

    # 通知所有 WebSocket 客户端
    await broadcast_telemetry(data_point)

    return data_point


@router.post("/batch", status_code=201)
async def report_telemetry_batch(payload: list[TelemetryReport], db: AsyncSession = Depends(get_db)):
    """批量遥测数据上报（最多100条）"""
    if len(payload) > 100:
        raise HTTPException(status_code=400, detail="单次批量上报不超过100条")

    data_points = []
    for item in payload:
        result = await db.execute(select(Device).where(Device.id == item.device_id))
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail=f"设备 {item.device_id} 不存在")
        data_points.append(DataPoint(
            device_id=item.device_id,
            metric_name=item.metric_name,
            value=item.value,
            unit=item.unit,
            timestamp=item.timestamp or datetime.now(timezone.utc),
        ))

    db.add_all(data_points)
    await db.flush()

    # 批量广播
    for dp in data_points:
        await broadcast_telemetry(dp)

    return {"inserted": len(data_points)}


@router.get("/", response_model=list[TelemetryResponse])
async def query_telemetry(
    device_id: int | None = None,
    metric_name: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """查询遥测数据（按时间倒序）"""
    query = select(DataPoint)
    if device_id:
        query = query.where(DataPoint.device_id == device_id)
    if metric_name:
        query = query.where(DataPoint.metric_name == metric_name)
    query = query.order_by(DataPoint.timestamp.desc()).limit(limit)

    result = await db.execute(query)
    return [TelemetryResponse.model_validate(dp) for dp in result.scalars().all()]


# --- WebSocket 实时推送 ---

async def broadcast_telemetry(data_point: DataPoint):
    """向所有连接的 WebSocket 客户端广播遥测数据"""
    if not connected_clients:
        return
    message = json.dumps({
        "device_id": data_point.device_id,
        "metric_name": data_point.metric_name,
        "value": data_point.value,
        "unit": data_point.unit,
        "timestamp": data_point.timestamp.isoformat(),
    })
    disconnected = set()
    for client in connected_clients:
        try:
            await client.send_text(message)
        except Exception:
            disconnected.add(client)
    connected_clients -= disconnected


@router.websocket("/ws")
async def websocket_realtime(websocket: WebSocket):
    """WebSocket 实时遥测数据推送端点"""
    await websocket.accept()
    connected_clients.add(websocket)
    try:
        while True:
            # 保持连接（心跳）
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        connected_clients.discard(websocket)

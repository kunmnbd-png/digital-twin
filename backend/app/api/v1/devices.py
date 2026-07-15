"""
设备管理 API
CRUD 操作：创建、查询、更新、删除设备
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import Device, DeviceStatus
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceResponse, DeviceListResponse

router = APIRouter()


@router.post("/", response_model=DeviceResponse, status_code=201)
async def create_device(payload: DeviceCreate, db: AsyncSession = Depends(get_db)):
    """注册新设备"""
    device = Device(
        name=payload.name,
        device_type=payload.device_type,
        location=payload.location,
        metadata_json=payload.metadata_json,
    )
    db.add(device)
    await db.flush()
    await db.refresh(device)
    return device


@router.get("/", response_model=DeviceListResponse)
async def list_devices(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    device_type: str | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """获取设备列表（支持分页和筛选）"""
    query = select(Device)
    count_query = select(func.count()).select_from(Device)

    if device_type:
        query = query.where(Device.device_type == device_type)
        count_query = count_query.where(Device.device_type == device_type)
    if status:
        query = query.where(Device.status == DeviceStatus(status))
        count_query = count_query.where(Device.status == DeviceStatus(status))

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(query.offset(skip).limit(limit).order_by(Device.created_at.desc()))
    devices = result.scalars().all()

    return DeviceListResponse(items=[DeviceResponse.model_validate(d) for d in devices], total=total)


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个设备详情"""
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    return device


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(device_id: int, payload: DeviceUpdate, db: AsyncSession = Depends(get_db)):
    """更新设备信息"""
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(device, key, value)

    await db.flush()
    await db.refresh(device)
    return device


@router.delete("/{device_id}", status_code=204)
async def delete_device(device_id: int, db: AsyncSession = Depends(get_db)):
    """删除设备（级联删除关联数据）"""
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    await db.delete(device)

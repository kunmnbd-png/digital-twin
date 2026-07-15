"""
告警管理 API
告警规则 CRUD + 告警记录查询/处理
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import AlertRule, AlertLog, AlertStatus, RuleSeverity, RuleOperator, Device
from app.schemas.alert import (
    AlertRuleCreate, AlertRuleResponse,
    AlertLogResponse, AlertLogListResponse, AlertResolve,
)

router = APIRouter()


# --- 告警规则 ---

@router.post("/rules", response_model=AlertRuleResponse, status_code=201)
async def create_alert_rule(payload: AlertRuleCreate, db: AsyncSession = Depends(get_db)):
    """创建告警规则"""
    # 验证设备存在
    result = await db.execute(select(Device).where(Device.id == payload.device_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="设备不存在")

    rule = AlertRule(
        device_id=payload.device_id,
        metric_name=payload.metric_name,
        rule_name=payload.rule_name,
        operator=RuleOperator(payload.operator),
        threshold=payload.threshold,
        severity=RuleSeverity(payload.severity),
        trend_count=payload.trend_count,
        description=payload.description,
    )
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    return rule


@router.get("/rules", response_model=list[AlertRuleResponse])
async def list_alert_rules(
    device_id: int | None = None,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
):
    """获取告警规则列表"""
    query = select(AlertRule)
    if device_id:
        query = query.where(AlertRule.device_id == device_id)
    if is_active is not None:
        query = query.where(AlertRule.is_active == is_active)
    result = await db.execute(query.order_by(AlertRule.created_at.desc()))
    return [AlertRuleResponse.model_validate(r) for r in result.scalars().all()]


@router.delete("/rules/{rule_id}", status_code=204)
async def delete_alert_rule(rule_id: int, db: AsyncSession = Depends(get_db)):
    """删除告警规则"""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    await db.delete(rule)


# --- 告警记录 ---

@router.get("/logs", response_model=AlertLogListResponse)
async def list_alert_logs(
    device_id: int | None = None,
    status: str | None = None,
    severity: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """获取告警记录列表（支持筛选和分页）"""
    query = select(AlertLog)
    count_query = select(func.count()).select_from(AlertLog)

    if device_id:
        query = query.where(AlertLog.device_id == device_id)
        count_query = count_query.where(AlertLog.device_id == device_id)
    if status:
        query = query.where(AlertLog.status == AlertStatus(status))
        count_query = count_query.where(AlertLog.status == AlertStatus(status))
    if severity:
        query = query.where(AlertLog.severity == severity)
        count_query = count_query.where(AlertLog.severity == severity)

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(query.order_by(AlertLog.triggered_at.desc()).offset(skip).limit(limit))
    logs = result.scalars().all()

    return AlertLogListResponse(
        items=[AlertLogResponse.model_validate(log) for log in logs],
        total=total,
    )


@router.patch("/logs/{log_id}/resolve", response_model=AlertLogResponse)
async def resolve_alert(log_id: int, payload: AlertResolve, db: AsyncSession = Depends(get_db)):
    """人工处理告警（确认/解决/忽略）"""
    result = await db.execute(select(AlertLog).where(AlertLog.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        raise HTTPException(status_code=404, detail="告警记录不存在")

    log.status = AlertStatus(payload.status)
    log.resolution_note = payload.resolution_note
    if payload.status in ("resolved", "ignored"):
        log.resolved_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(log)
    return log

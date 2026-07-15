"""
设备模型 (devices)
存储物联网设备基本信息和状态
"""

import enum
from datetime import datetime

from sqlalchemy import String, DateTime, func, Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DeviceStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="设备名称")
    device_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="设备类型（sensor/actuator/controller）")
    location: Mapped[str] = mapped_column(String(200), default="", comment="设备物理位置")
    status: Mapped[DeviceStatus] = mapped_column(
        SAEnum(DeviceStatus),
        default=DeviceStatus.OFFLINE,
        nullable=False,
        comment="设备状态",
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, default=None, comment="设备扩展元数据（JSONB）")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # 关系
    data_points: Mapped[list["DataPoint"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    alert_rules: Mapped[list["AlertRule"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    alert_logs: Mapped[list["AlertLog"]] = relationship(back_populates="device", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Device(id={self.id}, name='{self.name}', status={self.status.value})>"

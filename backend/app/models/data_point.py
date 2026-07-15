"""
数据点模型 (data_points)
存储设备上报的实时遥测数据
"""

from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DataPoint(Base):
    __tablename__ = "data_points"
    __table_args__ = (
        Index("ix_data_points_device_metric", "device_id", "metric_name"),
        Index("ix_data_points_timestamp", "timestamp"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="指标名称（如 temperature, humidity）")
    value: Mapped[float] = mapped_column(Float, nullable=False, comment="指标数值")
    unit: Mapped[str] = mapped_column(String(20), default="", comment="单位（如 °C, %, rpm）")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, comment="数据采集时间戳"
    )

    # 关系
    device: Mapped["Device"] = relationship(back_populates="data_points")

    def __repr__(self) -> str:
        return f"<DataPoint(device_id={self.device_id}, metric='{self.metric_name}', value={self.value})>"

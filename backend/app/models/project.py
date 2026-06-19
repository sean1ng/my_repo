"""Project and design calculation models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ProjectStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class CalcType(StrEnum):
    STORMWATER = "stormwater"         # 雨水量计算
    SEWER_CAPACITY = "sewer_capacity"   # 管道水力计算
    DETENTION = "detention"           # 调蓄池计算
    PUMP_STATION = "pump_station"     # 泵站计算
    SWMM_SIM = "swmm_simulation"     # SWMM整体模拟


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location: Mapped[str | None] = mapped_column(String(512), comment="项目地点")
    # 设计参数: 暴雨强度公式参数、重现期、汇水面积等
    design_params: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, name="project_status"), default=ProjectStatus.DRAFT
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    owner = relationship("User", back_populates="projects")
    calculations: Mapped[list["DesignCalculation"]] = relationship(
        "DesignCalculation", back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Project {self.name}>"


class DesignCalculation(Base):
    """Record of a design calculation for audit trail."""

    __tablename__ = "design_calculations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    calc_type: Mapped[CalcType] = mapped_column(
        Enum(CalcType, name="calc_type"), nullable=False
    )
    input_params: Mapped[dict] = mapped_column(JSONB, nullable=False)
    output_results: Mapped[dict | None] = mapped_column(JSONB)
    standard_refs: Mapped[dict | None] = mapped_column(
        JSONB, comment="引用的规范条文"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="calculations")

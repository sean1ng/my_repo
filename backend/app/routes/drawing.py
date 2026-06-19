"""Drawing generation routes — CAD output (DXF)."""

from __future__ import annotations

import io
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.drawing_service import DrawingService

router = APIRouter(prefix="/api/drawing", tags=["drawing"])

drawing_service = DrawingService()


class PlanViewRequest(BaseModel):
    """管道平面布置图参数."""
    project_name: str = "排水管道平面布置图"
    scale: str = "1:500"
    pipes: list[dict] = Field(
        default_factory=list,
        description="List of {x1,y1,x2,y2,diameter,label}"
    )
    manholes: list[dict] = Field(
        default_factory=list,
        description="List of {x,y,diameter,label,ground_elev,invert_elev}"
    )


class ProfileViewRequest(BaseModel):
    """管道纵断面图参数."""
    project_name: str = "排水管道纵断面图"
    pipes: list[dict] = Field(
        default_factory=list,
        description="List of {chainage,ground_elev,invert_elev,diameter,slope,length}"
    )


@router.post("/plan-view")
async def generate_plan_view(
    payload: PlanViewRequest,
    current_user: User = Depends(get_current_user),
):
    """生成管道平面布置图 DXF."""
    dxf_bytes = drawing_service.generate_plan_view(
        project_name=payload.project_name,
        scale=payload.scale,
        pipes=payload.pipes,
        manholes=payload.manholes,
    )
    filename = f"plan_{uuid.uuid4().hex[:8]}.dxf"
    return StreamingResponse(
        io.BytesIO(dxf_bytes),
        media_type="application/dxf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/profile-view")
async def generate_profile_view(
    payload: ProfileViewRequest,
    current_user: User = Depends(get_current_user),
):
    """生成管道纵断面图 DXF."""
    dxf_bytes = drawing_service.generate_profile_view(
        project_name=payload.project_name,
        pipes=payload.pipes,
    )
    filename = f"profile_{uuid.uuid4().hex[:8]}.dxf"
    return StreamingResponse(
        io.BytesIO(dxf_bytes),
        media_type="application/dxf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

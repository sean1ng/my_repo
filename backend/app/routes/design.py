"""Design calculation routes — hydraulic computation, SWMM simulation."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.project import Project, DesignCalculation, CalcType

router = APIRouter(prefix="/api/design", tags=["design"])


# ── Request schemas ──

class StormwaterCalcRequest(BaseModel):
    project_id: str | None = None
    catchment_area_ha: float = Field(gt=0, description="汇水面积 (公顷)")
    design_return_period: int = Field(
        default=3, ge=1, le=100, description="设计重现期 (年)"
    )
    runoff_coefficient: float = Field(
        default=0.65, gt=0, le=1.0, description="径流系数"
    )
    concentration_time_min: float = Field(
        default=15, gt=0, description="集水时间 (分钟)"
    )
    # 暴雨强度公式参数 (q = A * (1 + C*lgP) / (t + b)^n)
    rain_A: float = Field(default=10.0, description="暴雨强度公式参数A")
    rain_C: float = Field(default=0.8, description="暴雨强度公式参数C")
    rain_b: float = Field(default=10.0, description="暴雨强度公式参数b")
    rain_n: float = Field(default=0.7, description="暴雨强度公式参数n")


class SewerCalcRequest(BaseModel):
    project_id: str | None = None
    flow_rate_Ls: float = Field(gt=0, description="设计流量 (L/s)")
    slope: float = Field(gt=0, description="管道坡度")
    roughness: float = Field(default=0.014, description="粗糙系数n")
    pipe_material: str = Field(default="concrete", description="管材")


@router.post("/stormwater")
async def calculate_stormwater(
    payload: StormwaterCalcRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    雨水设计流量计算（推理公式法）。

    Q = ψ · q · F
    q = A * (1 + C·lgP) / (t + b)^n
    """
    import math

    P = payload.design_return_period
    A = payload.rain_A
    C = payload.rain_C
    b = payload.rain_b
    n = payload.rain_n
    t = payload.concentration_time_min
    psi = payload.runoff_coefficient
    F = payload.catchment_area_ha

    # 暴雨强度 q (L/s·ha)
    q = A * (1 + C * math.log10(P)) / ((t + b) ** n)

    # 设计流量 Q (L/s)
    Q = psi * q * F

    # Q (m³/s)
    Q_m3s = Q / 1000.0

    result = {
        "rainfall_intensity_L_s_ha": round(q, 2),
        "design_flow_L_s": round(Q, 2),
        "design_flow_m3_s": round(Q_m3s, 4),
        "input_params": {
            "catchment_area_ha": F,
            "return_period_yr": P,
            "runoff_coefficient": psi,
            "concentration_time_min": t,
            "rain_formula_params": {"A": A, "C": C, "b": b, "n": n},
        },
    }

    # If project_id provided, save calculation
    if payload.project_id:
        calc = DesignCalculation(
            project_id=payload.project_id,
            calc_type=CalcType.STORMWATER,
            input_params=payload.model_dump(),
            output_results=result,
        )
        db.add(calc)
        await db.flush()

    return result


@router.post("/sewer-capacity")
async def calculate_sewer_capacity(
    payload: SewerCalcRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    管道水力计算 (Manning公式)。

    满管流: Q = A * (1/n) * R^(2/3) * S^(1/2)
    迭代求解管径
    """
    Q = payload.flow_rate_Ls / 1000.0  # L/s → m³/s
    S = payload.slope
    n = payload.roughness

    # 管径范围 300mm ~ 3000mm
    best_d_m = 0.3
    for d_cm in range(30, 301, 1):
        D = d_cm / 100.0
        A_cross = 3.1416 / 4 * D**2
        R = D / 4  # 满管水力半径
        Q_calc = A_cross * (1 / n) * R ** (2 / 3) * S**0.5
        if Q_calc >= Q:
            best_d_m = D
            break

    # 流速
    A_final = 3.1416 / 4 * best_d_m**2
    v = Q / A_final  # m/s

    # 充满度校核 (简化: 按满管流设计，实际需查表)
    result = {
        "pipe_diameter_mm": round(best_d_m * 1000),
        "flow_velocity_m_s": round(v, 2),
        "full_capacity_L_s": round(1000 * A_final * (1 / n) * (best_d_m / 4) ** (2 / 3) * S**0.5, 1),
        "is_velocity_ok": 0.6 <= v <= 5.0,  # GB 50014 流速范围
        "warnings": [],
    }

    if v < 0.6:
        result["warnings"].append("流速低于最小流速0.6m/s，建议增大坡度")
    if v > 5.0:
        result["warnings"].append("流速超过5.0m/s，建议减小坡度或改用耐磨管材")

    return result

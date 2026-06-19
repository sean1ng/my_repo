"""Celery background tasks — SWMM simulation, CAD generation, document processing."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from app.core.celery_app import celery_app


@celery_app.task(bind=True, name="run_swmm_simulation")
def run_swmm_simulation(self, inp_content: str, project_id: str) -> dict[str, Any]:
    """
    Run a SWMM simulation asynchronously.

    Args:
        inp_content: SWMM input file content (plain text)
        project_id: UUID string of the project

    Returns:
        Summary of simulation results
    """
    self.update_state(state="STARTED", meta={"progress": 0, "step": "initializing"})

    try:
        from pyswmm import Simulation, Nodes, Links
        import tempfile
        import os

        # Write inp to temp file
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".inp", delete=False, encoding="utf-8"
        ) as f:
            f.write(inp_content)
            inp_path = f.name

        self.update_state(state="STARTED", meta={"progress": 20, "step": "running_simulation"})

        # Run simulation
        with Simulation(inp_path) as sim:
            sim.execute()

        self.update_state(state="STARTED", meta={"progress": 70, "step": "collecting_results"})

        # Collect results (placeholder — real implementation would extract time series)
        results = {
            "status": "completed",
            "project_id": project_id,
            "total_flooding": 0.0,
            "max_flow": 0.0,
            "nodes_analyzed": 0,
        }

        # Cleanup
        os.unlink(inp_path)

        return results

    except Exception as e:
        self.update_state(state="FAILURE", meta={"error": str(e)})
        raise


@celery_app.task(bind=True, name="generate_cad_drawing")
def generate_cad_drawing(
    self,
    project_id: str,
    drawing_type: str,  # "plan" | "profile"
    drawing_params: dict[str, Any],
) -> dict[str, Any]:
    """
    Generate a CAD drawing asynchronously and upload to MinIO.

    Returns:
        S3 key and preview URL
    """
    self.update_state(state="STARTED", meta={"progress": 0})

    from app.services.drawing_service import DrawingService

    svc = DrawingService()

    if drawing_type == "plan":
        dxf_bytes = svc.generate_plan_view(**drawing_params)
    elif drawing_type == "profile":
        dxf_bytes = svc.generate_profile_view(**drawing_params)
    else:
        raise ValueError(f"Unknown drawing type: {drawing_type}")

    # Upload to MinIO
    key = f"drawings/{project_id}/{drawing_type}_{uuid.uuid4().hex[:8]}.dxf"

    # TODO: actual MinIO upload
    # from app.services.storage import upload_file
    # url = upload_file(dxf_bytes, key)

    return {
        "status": "completed",
        "s3_key": key,
        "size_bytes": len(dxf_bytes),
    }


@celery_app.task(bind=True, name="process_standard_document")
def process_standard_document(
    self,
    file_content: bytes,
    filename: str,
    standard_code: str,
    uploaded_by: str,
) -> dict[str, Any]:
    """
    Process a standard document asynchronously — parse, chunk, embed.
    For large documents (100+ pages), this can take minutes.
    """
    self.update_state(state="STARTED", meta={"progress": 0, "step": "parsing"})

    async def _process():
        from app.core.database import async_session_factory
        from app.services.spec_service import spec_service

        async with async_session_factory() as db:
            result = await spec_service.ingest_document(
                db=db,
                filename=filename,
                content=file_content,
                standard_code=standard_code,
                uploaded_by=uuid.UUID(uploaded_by),
            )
            return result

    result = asyncio.run(_process())

    return {
        "status": "completed",
        "standard_id": result.standard_id,
        "chunks_created": result.chunks_created,
    }

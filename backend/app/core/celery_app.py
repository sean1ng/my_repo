"""Celery application for async tasks (SWMM sim, CAD generation)."""

from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "drainage_design",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.services.tasks",  # will be created later
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_soft_time_limit=600,   # 10 min soft limit
    task_time_limit=900,        # 15 min hard limit
)

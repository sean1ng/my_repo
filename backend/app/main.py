"""FastAPI main application — 智能排水设计助手 API."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routes import auth, ai, design, drawing, specification

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown events."""
    # Startup: verify DB connection
    from app.core.database import engine
    try:
        async with engine.connect() as conn:
            await conn.execute(
                __import__("sqlalchemy").text("SELECT 1")
            )
        print("[OK] Database connection verified")
    except Exception as e:
        print(f"[WARN] Database not available at startup: {e}")
        print("      The app will start but database features won't work until DB is up.")

    yield

    # Shutdown
    await engine.dispose()
    print("[OK] Database connections closed")


app = FastAPI(
    title="智能排水设计助手 API",
    description=(
        "AI-powered drainage design assistant.\n\n"
        "Features:\n"
        "- 规范智能检索 (RAG)\n"
        "- 排水设计计算\n"
        "- CAD图纸生成\n"
        "- AI设计对话"
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",    # Vite dev
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers ──
app.include_router(auth.router)
app.include_router(specification.router)
app.include_router(design.router)
app.include_router(drawing.router)
app.include_router(ai.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": "0.1.0", "service": "drainage-design-assistant"}

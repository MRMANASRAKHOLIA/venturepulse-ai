"""
VenturePulse AI – Main FastAPI Application Entrypoint.
"""
from __future__ import annotations

import contextlib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints.automation import router as automation_router
from app.api.v1.endpoints.workspaces import router as workspace_router
from app.core.config import settings
from app.db.init_db import init_db, seed_demo_data
from app.services.automation.orchestrator import WorkflowScheduler


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure database schema exists and seed demo data
    try:
        await init_db()
        await seed_demo_data()
    except Exception as e:
        print(f"Database init exception: {e}")

    # Start the autonomous background scheduler
    await WorkflowScheduler.start()
    yield
    # Shutdown
    await WorkflowScheduler.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="VenturePulse AI Autonomous Intelligence & Business Analytics Platform",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permits local development frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(workspace_router, prefix=settings.API_V1_STR)
app.include_router(automation_router, prefix=settings.API_V1_STR)

@app.get("/health", tags=["System Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "scheduler_timezone": settings.SCHEDULER_TIMEZONE,
    }

# Serve Frontend SPA
import os
from fastapi.staticfiles import StaticFiles

frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

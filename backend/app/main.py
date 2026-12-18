from contextlib import asynccontextmanager
from collections import defaultdict
import logging
import os
from pathlib import Path
import sys
import time

# Allow running `python backend/app/main.py` directly as well as via `uvicorn --app-dir backend`
if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.config import settings
from app.database import engine, Base, SessionLocal
import app.models  # Ensure all SQLAlchemy models are registered
from app.api import (
    auth_router,
    profile_router,
    workout_router,
    chat_router,
    progress_router,
    export_router,
    family_router,
    reflection_router
)

logger = logging.getLogger(__name__)

# Auto-create tables on startup (non-destructive: preserves existing records)
Base.metadata.create_all(bind=engine)


def _start_scheduler():
    """Initialize APScheduler for Sunday evening weekly reflections."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        from app.services.reflection_service import create_or_update_reflection
        from app.models.user import User

        def scheduled_sunday_reflections():
            """Scheduled job: Generates weekly reflection for all active users every Sunday evening."""
            logger.info("Executing scheduled Sunday weekly reflection job...")
            db = SessionLocal()
            try:
                users = db.query(User).all()
                for u in users:
                    try:
                        create_or_update_reflection(db=db, user_id=u.id)
                    except Exception as e:
                        logger.warning(f"Error generating reflection for user {u.id}: {e}")
            finally:
                db.close()

        scheduler = BackgroundScheduler()
        # Runs every Sunday at 20:00 (8 PM)
        scheduler.add_job(
            scheduled_sunday_reflections,
            trigger=CronTrigger(day_of_week="sun", hour=20, minute=0),
            id="weekly_sunday_reflection",
            replace_existing=True
        )
        scheduler.start()
        return scheduler
    except Exception as sched_err:
        logger.warning(f"Could not initialize background scheduler: {sched_err}")
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = _start_scheduler()
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


app = FastAPI(
    title="FitGuide API",
    description="Safe, Adaptive AI Exercise Recommendation System with Clinical Guardrails, Family Mode & Weekly Reflection",
    version="1.1.0",
    lifespan=lifespan
)

# CORS configuration (same-origin in single-service production; configurable via CORS_ORIGINS)
_cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=("*" not in _cors_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pure ASGI rate-limiter middleware (Fast & safe without BaseHTTPMiddleware anyio locks)
class ASGIRateLimitMiddleware:
    def __init__(self, app):
        self.app = app
        self.store = defaultdict(list)
        self.window = 60
        self.max_requests = 40

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope.get("path", "")
            if path.startswith("/api/chat") or path.startswith("/api/workout/generate") or path.startswith("/api/family/plan"):
                client = scope.get("client")
                client_ip = client[0] if client else "127.0.0.1"
                now = time.time()
                self.store[client_ip] = [ts for ts in self.store[client_ip] if now - ts < self.window]
                if len(self.store[client_ip]) >= self.max_requests:
                    res = JSONResponse(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        content={"detail": "Too many requests. Please wait a moment before trying again."}
                    )
                    await res(scope, receive, send)
                    return
                self.store[client_ip].append(now)

        await self.app(scope, receive, send)


app.add_middleware(ASGIRateLimitMiddleware)

# Mount routers under /api
app.include_router(auth_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(workout_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(export_router, prefix="/api")
app.include_router(family_router, prefix="/api")
app.include_router(reflection_router, prefix="/api")


@app.get("/api/info")
def api_info():
    return {
        "app": "FitGuide API",
        "status": "online",
        "guidance": "General wellness only, not medical advice.",
        "version": "1.1.0",
        "features": ["Personalized Workout Plans", "Family Mode", "Weekly Reflection"]
    }


@app.get("/api/health")
def health_check():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        logger.error(f"Database health check failed: {exc}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "disconnected"}
        )


# Ensure unknown /api routes return JSON 404 instead of falling through to index.html
@app.api_route(
    "/api/{rest_of_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
    include_in_schema=False
)
def api_not_found(rest_of_path: str):
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"API endpoint '/api/{rest_of_path}' not found"
    )


# Serve production-built React frontend (frontend/dist)
FRONTEND_DIST_DIR = settings.frontend_dist_path
_assets_dir = FRONTEND_DIST_DIR / "assets"
if _assets_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="frontend-assets")


@app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
def serve_frontend(full_path: str):
    # Guard against accidental /api match
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API endpoint '/{full_path}' not found"
        )

    dist_dir = settings.frontend_dist_path.resolve()
    index_file = dist_dir / "index.html"

    # Serve static files from frontend/dist (favicon, robots.txt, assets fallback, etc.)
    if full_path:
        candidate = (dist_dir / full_path).resolve()
        if candidate.is_relative_to(dist_dir) and candidate.is_file():
            return FileResponse(candidate)

    # SPA fallback for root and nested frontend routes (supports direct navigation & refresh)
    if index_file.is_file():
        return FileResponse(index_file)

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "app": "FitGuide API",
            "status": "online",
            "frontend": "not built",
            "message": "Run `npm run build --prefix frontend` to serve the unified web application.",
            "docs": "/docs"
        }
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", settings.PORT))
    uvicorn.run(app, host="0.0.0.0", port=port)

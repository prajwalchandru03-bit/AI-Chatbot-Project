from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
from collections import defaultdict
import logging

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

# Auto-create tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FitGuide API",
    description="Safe, Adaptive AI Exercise Recommendation System with Clinical Guardrails, Family Mode & Weekly Reflection",
    version="1.1.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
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

# Initialize APScheduler for Sunday Evening Reflections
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
except Exception as sched_err:
    logger.warning(f"Could not initialize background scheduler: {sched_err}")

# Mount routers under /api
app.include_router(auth_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(workout_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(export_router, prefix="/api")
app.include_router(family_router, prefix="/api")
app.include_router(reflection_router, prefix="/api")

@app.get("/")
def root():
    return {
        "app": "FitGuide API",
        "status": "online",
        "guidance": "General wellness only, not medical advice.",
        "version": "1.1.0",
        "features": ["Personalized Workout Plans", "Family Mode", "Weekly Reflection"]
    }

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "database": "connected"}

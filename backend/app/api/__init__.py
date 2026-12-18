from app.api.auth import router as auth_router
from app.api.profile import router as profile_router
from app.api.workout import router as workout_router
from app.api.chat import router as chat_router
from app.api.progress import router as progress_router
from app.api.export import router as export_router
from app.api.family import router as family_router
from app.api.reflection import router as reflection_router

__all__ = [
    "auth_router",
    "profile_router",
    "workout_router",
    "chat_router",
    "progress_router",
    "export_router",
    "family_router",
    "reflection_router"
]

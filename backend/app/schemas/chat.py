from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any
from datetime import datetime
from app.schemas.workout import WorkoutPlan

class ChatMessageCreate(BaseModel):
    content: str
    context: Optional[str] = None

class QuickAdaptRequest(BaseModel):
    action: str # "10_minutes", "easier", "harder", "knee_pain", "stressed", "desk_break"
    custom_note: Optional[str] = None

class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    timestamp: datetime
    plan_payload: Optional[WorkoutPlan] = None
    is_emergency: bool = False
    needs_clearance: bool = False

    model_config = ConfigDict(from_attributes=True)

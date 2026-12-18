from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal
from datetime import date, datetime

class ExerciseItem(BaseModel):
    name: str
    duration_or_reps: str
    how_to: str
    modification_if_hard: str
    modification_if_easy: str

class WorkoutPlan(BaseModel):
    title: str
    total_minutes: int
    intensity: Literal["low", "moderate", "high"]
    warmup: List[ExerciseItem] = Field(default_factory=list)
    main_set: List[ExerciseItem] = Field(default_factory=list)
    cooldown: List[ExerciseItem] = Field(default_factory=list)
    condition_tips: List[str] = Field(default_factory=list)
    stop_if: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "This is general wellness guidance, not medical advice. "
        "Consult your doctor, especially if you have a health condition."
    )

class WorkoutFeedback(BaseModel):
    workout_id: int
    feedback_rating: Literal["too_easy", "just_right", "too_hard"]
    user_notes: Optional[str] = None

class PreWorkoutCheckRequest(BaseModel):
    pain: bool = False
    pain_description: Optional[str] = None
    dizziness: bool = False
    energy_level: Literal["low", "normal", "high"] = "normal"
    time_override_minutes: Optional[int] = None

class WorkoutLogCreate(BaseModel):
    title: str
    total_minutes: int
    intensity: str
    plan_json: str
    completed: bool = True
    feedback_rating: Optional[str] = None
    user_notes: Optional[str] = None

class WorkoutLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: date
    title: str
    total_minutes: int
    intensity: str
    completed: bool
    feedback_rating: Optional[str] = None
    user_notes: Optional[str] = None
    logged_at: datetime
    plan: Optional[WorkoutPlan] = None

    model_config = ConfigDict(from_attributes=True)

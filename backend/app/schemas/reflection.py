from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Dict, Any
from datetime import date, datetime

class NextWeekAdjustments(BaseModel):
    intensity_change: Literal["decrease", "same", "increase"]
    suggested_days_per_week: int = Field(ge=1, le=7)
    focus_area: str
    tiny_goal: str

class WeeklyStats(BaseModel):
    workouts_completed: int
    workouts_planned: int
    completion_rate: float
    total_active_minutes: int
    current_streak: int
    feedback_counts: Dict[str, int]
    pain_trend: Literal["none", "down", "stable", "up"]
    pain_occurrences: int
    most_skipped_days: List[str]
    mood_energy_notes: List[str] = Field(default_factory=list)
    family_breakdown: Optional[List[Dict[str, Any]]] = None

class WeeklyReflectionResponse(BaseModel):
    id: int
    user_id: int
    week_start_date: date
    week_end_date: date
    stats: WeeklyStats
    summary_text: str
    wins: List[str]
    watch_outs: List[str]
    next_week_adjustments: NextWeekAdjustments
    doctor_flag: bool
    applied: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ApplyAdjustmentRequest(BaseModel):
    reflection_id: int

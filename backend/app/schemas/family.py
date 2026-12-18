from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal
from datetime import datetime
from app.schemas.extraction import HealthExtractionResult

class FamilyMemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    age: int = Field(..., ge=5, le=120)
    sex: Optional[str] = "prefer_not_to_say"
    activity_level: str = "light"
    raw_health_text: str = Field(default="none", description="Free-text health description in own words")
    doctor_clearance_confirmed: bool = False

class FamilyMemberUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(None, ge=5, le=120)
    sex: Optional[str] = None
    activity_level: Optional[str] = None
    raw_health_text: Optional[str] = None
    doctor_clearance_confirmed: Optional[bool] = None

class FamilyMemberResponse(BaseModel):
    id: int
    owner_user_id: int
    name: str
    age: int
    sex: Optional[str] = None
    activity_level: str
    raw_health_text: Optional[str] = None
    risk_level: str
    intensity_cap: str
    doctor_clearance_confirmed: bool
    health_notes: Optional[dict] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FamilyPlanRequest(BaseModel):
    member_ids: List[int] = Field(..., min_length=1, description="Selected family members")
    total_minutes: Literal[10, 15, 20] = Field(default=15)

class PerMemberVersion(BaseModel):
    member_id: int
    member_name: str
    role_or_version: str
    easier_option: str
    harder_option: str
    safety_note: str

class FamilyPlanResponse(BaseModel):
    title: str
    total_minutes: int
    shared_activity_steps: List[str]
    per_member_versions: List[PerMemberVersion]
    fun_challenge: str
    stop_if: List[str]
    disclaimer: str = (
        "FitGuide gives general wellness guidance, not medical advice. "
        "Consult your doctor, especially if any member has an underlying health condition."
    )
    participating_members: List[dict]
    excluded_members: List[dict] = Field(default_factory=list)

class FamilySharedLogRequest(BaseModel):
    plan_title: str
    total_minutes: int
    participating_member_ids: List[int]
    user_notes: Optional[str] = None

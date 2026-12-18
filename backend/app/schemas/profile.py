from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

class ProfileBase(BaseModel):
    age: int = Field(ge=5, le=120)
    sex: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: str = Field(default="light") # sedentary, light, moderate, active
    primary_goal: str = Field(default="stay healthy") # stay healthy, lose weight, build strength, improve flexibility, reduce stress
    minutes_available: int = Field(default=30, ge=5, le=180)
    equipment: str = Field(default="none") # none, home, gym
    raw_health_text: Optional[str] = "none"
    doctor_clearance_confirmed: bool = False
    preferred_language: str = "en"

class ProfileCreate(ProfileBase):
    pass

class ProfileUpdate(BaseModel):
    age: Optional[int] = Field(None, ge=5, le=120)
    sex: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: Optional[str] = None
    primary_goal: Optional[str] = None
    minutes_available: Optional[int] = Field(None, ge=5, le=180)
    equipment: Optional[str] = None
    raw_health_text: Optional[str] = None
    doctor_clearance_confirmed: Optional[bool] = None
    preferred_language: Optional[str] = None

class ProfileResponse(ProfileBase):
    id: int
    user_id: int
    current_risk_level: str
    intensity_cap: str
    extracted_conditions: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)

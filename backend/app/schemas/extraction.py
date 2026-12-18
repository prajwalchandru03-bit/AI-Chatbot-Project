from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class HealthExtractionResult(BaseModel):
    conditions: List[str] = Field(default_factory=list)
    body_areas: List[str] = Field(default_factory=list)
    severity: Literal["mild", "moderate", "severe", "unknown"] = "unknown"
    medications: List[str] = Field(default_factory=list)
    doctor_clearance: Literal["yes", "no", "partial", "unknown"] = "unknown"
    doctor_restrictions: List[str] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high", "unknown"] = "unknown"
    red_flag: bool = False
    needs_follow_up: bool = False
    follow_up_question: Optional[str] = None

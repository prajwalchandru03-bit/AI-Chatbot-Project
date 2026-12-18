import json
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.reflection import WeeklyReflection
from app.schemas.reflection import WeeklyReflectionResponse, WeeklyStats, NextWeekAdjustments, ApplyAdjustmentRequest
from app.api.deps import get_current_user
from app.services.reflection_service import compute_weekly_stats, create_or_update_reflection

router = APIRouter(prefix="/reflections", tags=["Weekly Reflection"])

def _format_reflection_response(r: WeeklyReflection) -> WeeklyReflectionResponse:
    stats_dict = json.loads(r.stats_json)
    wins_list = json.loads(r.wins_json)
    watch_outs_list = json.loads(r.watch_outs_json)
    adj_dict = json.loads(r.adjustment_json)

    return WeeklyReflectionResponse(
        id=r.id,
        user_id=r.user_id,
        week_start_date=r.week_start_date,
        week_end_date=r.week_end_date,
        stats=WeeklyStats(**stats_dict),
        summary_text=r.summary_text,
        wins=wins_list,
        watch_outs=watch_outs_list,
        next_week_adjustments=NextWeekAdjustments(**adj_dict),
        doctor_flag=r.doctor_flag,
        applied=r.applied,
        created_at=r.created_at
    )

@router.get("/latest", response_model=dict)
def get_latest_reflection(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve the most recent weekly reflection for the user."""
    r = (
        db.query(WeeklyReflection)
        .filter(WeeklyReflection.user_id == current_user.id)
        .order_by(WeeklyReflection.week_end_date.desc(), WeeklyReflection.id.desc())
        .first()
    )
    if not r:
        return {"has_reflection": False, "reflection": None}

    return {"has_reflection": True, "reflection": _format_reflection_response(r).model_dump()}

@router.get("/history", response_model=List[WeeklyReflectionResponse])
def get_reflection_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List historical weekly reflections."""
    reflections = (
        db.query(WeeklyReflection)
        .filter(WeeklyReflection.user_id == current_user.id)
        .order_by(WeeklyReflection.week_end_date.desc())
        .limit(12)
        .all()
    )
    return [_format_reflection_response(r) for r in reflections]

@router.post("/generate", response_model=WeeklyReflectionResponse)
def generate_weekly_reflection_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    On-demand manual trigger:
    Computes past 7-day stats in Python, calls LLM for summary/adjustments,
    enforces safety rules, and saves new reflection.
    """
    reflection = create_or_update_reflection(db=db, user_id=current_user.id)
    return _format_reflection_response(reflection)

@router.post("/apply", response_model=dict)
def apply_weekly_adjustments(
    req: ApplyAdjustmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    User confirms 'Apply to next week's plan'.
    Marks reflection applied and adapts user's intensity cap if safely permitted.
    """
    reflection = (
        db.query(WeeklyReflection)
        .filter(WeeklyReflection.id == req.reflection_id, WeeklyReflection.user_id == current_user.id)
        .first()
    )
    if not reflection:
        raise HTTPException(status_code=404, detail="Weekly reflection not found.")

    reflection.applied = True
    adj = json.loads(reflection.adjustment_json)
    intensity_change = adj.get("intensity_change", "same")

    profile = current_user.profile
    if profile:
        if intensity_change == "decrease":
            if profile.intensity_cap == "high":
                profile.intensity_cap = "moderate"
            elif profile.intensity_cap == "moderate":
                profile.intensity_cap = "low"
        elif intensity_change == "increase":
            if profile.current_risk_level == "low" and profile.age >= 18 and profile.age < 65:
                if profile.intensity_cap == "low":
                    profile.intensity_cap = "moderate"
                elif profile.intensity_cap == "moderate":
                    profile.intensity_cap = "high"

    db.commit()
    return {
        "message": "Adjustments applied to next week's plans!",
        "new_intensity_cap": profile.intensity_cap if profile else None,
        "tiny_goal": adj.get("tiny_goal")
    }

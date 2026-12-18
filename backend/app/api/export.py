import json
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.workout import WorkoutLog
from app.api.deps import get_current_user
from app.services.pdf_service import generate_doctor_summary_pdf

router = APIRouter(prefix="/export", tags=["Clinical PDF Export"])

@router.get("/doctor-summary")
def export_doctor_summary_pdf(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Doctor-share summary:
    Generates and downloads an exportable clinical PDF containing
    user profile, health conditions, active workout plan, and compliance logs.
    """
    profile = current_user.profile
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A profile is required to generate the doctor summary."
        )

    # Extract conditions dict
    extracted_dict = {}
    if profile.extracted_conditions_json:
        try:
            extracted_dict = json.loads(profile.extracted_conditions_json)
        except Exception:
            extracted_dict = {}

    profile_data = {
        "age": profile.age,
        "sex": profile.sex,
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "activity_level": profile.activity_level,
        "primary_goal": profile.primary_goal,
        "minutes_available": profile.minutes_available,
        "current_risk_level": profile.current_risk_level,
        "intensity_cap": profile.intensity_cap,
        "doctor_clearance_confirmed": profile.doctor_clearance_confirmed,
        "raw_health_text": profile.raw_health_text
    }

    # Fetch latest workout plan
    latest_log = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == current_user.id)
        .order_by(WorkoutLog.log_date.desc(), WorkoutLog.id.desc())
        .first()
    )
    current_plan = {}
    if latest_log and latest_log.plan_json:
        try:
            current_plan = json.loads(latest_log.plan_json)
        except Exception:
            current_plan = {}

    # Fetch recent logs
    recent_logs_objs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == current_user.id)
        .order_by(WorkoutLog.log_date.desc())
        .limit(10)
        .all()
    )
    recent_logs = [
        {
            "log_date": str(l.log_date),
            "title": l.title,
            "completed": l.completed,
            "feedback_rating": l.feedback_rating
        }
        for l in recent_logs_objs
    ]

    pdf_bytes = generate_doctor_summary_pdf(
        user_email=current_user.email,
        profile_data=profile_data,
        extracted_conditions=extracted_dict,
        current_plan=current_plan,
        recent_logs=recent_logs
    )

    filename = f"FitGuide_Doctor_Summary_{current_user.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Access-Control-Expose-Headers": "Content-Disposition"
        }
    )

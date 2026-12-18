import json
from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.workout import WorkoutLog
from app.models.reflection import WeeklyReflection
from app.schemas.workout import WorkoutPlan, WorkoutFeedback, WorkoutLogCreate, WorkoutLogResponse
from app.schemas.extraction import HealthExtractionResult
from app.api.deps import get_current_user
from app.llm.client import llm_client
from app.llm.rag import rag_engine
from app.safety.rules import evaluate_safety
from app.safety.post_filter import post_filter_plan

router = APIRouter(prefix="/workout", tags=["Workout Plan Generation & Logs"])

@router.post("/generate", response_model=dict)
def generate_workout(
    context_notes: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Plan Generation Pipeline (LLM Call #2):
    1. Reads user profile & decrypted health history.
    2. Incorporates latest weekly reflection adjustments if active.
    3. Runs Deterministic Safety Engine.
    4. Retrieves top-k guideline chunks from WHO knowledge base via RAG.
    5. Generates Plan via LLM (or clinical fallback).
    6. Post-generation filter blocks/replaces prohibited exercises and applies intensity cap.
    7. Stores in WorkoutLog and returns verified plan.
    """
    profile = current_user.profile
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile must be created before generating a workout plan."
        )

    # 1. Parse extracted conditions
    extracted_data = {}
    if profile.extracted_conditions_json:
        try:
            extracted_data = json.loads(profile.extracted_conditions_json)
        except Exception:
            extracted_data = {}
    extraction = HealthExtractionResult(**extracted_data) if extracted_data else HealthExtractionResult()

    # Feature B Integration: Ingest latest Weekly Reflection adjustments
    latest_reflection = (
        db.query(WeeklyReflection)
        .filter(WeeklyReflection.user_id == current_user.id)
        .order_by(WeeklyReflection.week_end_date.desc(), WeeklyReflection.id.desc())
        .first()
    )
    if latest_reflection and latest_reflection.adjustment_json:
        try:
            adj = json.loads(latest_reflection.adjustment_json)
            focus = adj.get("focus_area")
            tiny_goal = adj.get("tiny_goal")
            if focus:
                context_notes = f"{context_notes} Weekly Reflection Focus: {focus}. Goal: {tiny_goal}".strip()
        except Exception:
            pass

    # 2. Re-verify safety rules
    safety = evaluate_safety(
        user_text=f"{profile.raw_health_text} {context_notes}",
        extraction=extraction,
        age=profile.age,
        doctor_clearance_confirmed=profile.doctor_clearance_confirmed
    )

    if safety["status"] == "emergency_halt":
        return {
            "status": "emergency_halt",
            "message": safety["message"],
            "plan": None
        }

    if safety["status"] == "clearance_required":
        from app.schemas.workout import ExerciseItem
        gentle_plan = WorkoutPlan(
            title="Gentle Restorative Walking & Breathing",
            total_minutes=15,
            intensity="low",
            warmup=[
                ExerciseItem(
                    name="Diaphragmatic Deep Breathing",
                    duration_or_reps="3 minutes",
                    how_to="Sit tall in a comfortable chair. Place hands on belly, inhale slowly through nose feeling belly expand, exhale gently through mouth.",
                    modification_if_hard="Lie down comfortably",
                    modification_if_easy="Pause for 2 seconds at the top of each breath"
                )
            ],
            main_set=[
                ExerciseItem(
                    name="Gentle Flat-Surface Walking",
                    duration_or_reps="10 minutes",
                    how_to="Walk at a relaxed, comfortable pace on a flat surface indoors or outdoors. Stop if you feel any discomfort.",
                    modification_if_hard="Take a seated rest every 3 minutes",
                    modification_if_easy="Walk for 15 minutes at steady pace"
                )
            ],
            cooldown=[
                ExerciseItem(
                    name="Seated Gentle Shoulder and Neck Release",
                    duration_or_reps="2 minutes",
                    how_to="Roll shoulders gently in small circles and tilt head gently from side to side.",
                    modification_if_hard="Keep neck still, just breathe",
                    modification_if_easy="Hold stretch for 10 seconds"
                )
            ],
            condition_tips=["Doctor clearance is recommended prior to resuming higher intensity activities."],
            stop_if=["Any chest discomfort or shortness of breath", "Dizziness or weakness"]
        )
        return {
            "status": "clearance_required",
            "message": safety["message"],
            "plan": gentle_plan.model_dump()
        }

    if safety["status"] == "follow_up_required":
        return {
            "status": "follow_up_required",
            "message": safety["message"],
            "plan": None
        }

    # 3. Retrieve RAG chunks
    rag_chunks = rag_engine.retrieve(
        query=f"{profile.primary_goal} {context_notes}",
        age=profile.age,
        conditions=extraction.conditions,
        top_k=3
    )

    # 4. Generate plan via LLM Call #2
    profile_dict = {
        "age": profile.age,
        "equipment": profile.equipment,
        "minutes_available": profile.minutes_available,
        "primary_goal": profile.primary_goal,
        "preferred_language": profile.preferred_language
    }

    raw_plan = llm_client.generate_workout_plan(
        profile_dict=profile_dict,
        extraction=extraction,
        intensity_cap=safety["intensity_cap"],
        avoided_movements=safety["avoided_movements"],
        rag_chunks=rag_chunks,
        context_notes=context_notes
    )

    # 5. Post-generation safety filter
    verified_plan = post_filter_plan(
        plan=raw_plan,
        intensity_cap=safety["intensity_cap"],
        avoided_movements=safety["avoided_movements"]
    )

    # 6. Save or update today's WorkoutLog
    today = date.today()
    log = db.query(WorkoutLog).filter(
        WorkoutLog.user_id == current_user.id,
        WorkoutLog.log_date == today,
        WorkoutLog.source == "individual"
    ).first()

    if not log:
        log = WorkoutLog(
            user_id=current_user.id,
            log_date=today,
            title=verified_plan.title,
            total_minutes=verified_plan.total_minutes,
            intensity=verified_plan.intensity,
            plan_json=json.dumps(verified_plan.model_dump()),
            completed=False,
            source="individual"
        )
        db.add(log)
    else:
        log.title = verified_plan.title
        log.total_minutes = verified_plan.total_minutes
        log.intensity = verified_plan.intensity
        log.plan_json = json.dumps(verified_plan.model_dump())
    db.commit()
    db.refresh(log)

    return {
        "status": "success",
        "workout_id": log.id,
        "plan": verified_plan.model_dump(),
        "safety_notes": safety["notes"]
    }

@router.get("/today", response_model=dict)
def get_today_workout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve today's active workout plan."""
    today = date.today()
    log = db.query(WorkoutLog).filter(
        WorkoutLog.user_id == current_user.id,
        WorkoutLog.log_date == today,
        WorkoutLog.source == "individual"
    ).first()
    if not log:
        return {"has_plan": False, "workout": None}

    plan_dict = json.loads(log.plan_json)
    return {
        "has_plan": True,
        "workout": {
            "id": log.id,
            "title": log.title,
            "total_minutes": log.total_minutes,
            "intensity": log.intensity,
            "completed": log.completed,
            "feedback_rating": log.feedback_rating,
            "plan": plan_dict
        }
    }

@router.post("/log", response_model=dict)
def log_workout_completion(
    log_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a workout as completed and record duration/notes/pain."""
    workout_id = log_data.get("workout_id")
    log = db.query(WorkoutLog).filter(WorkoutLog.id == workout_id, WorkoutLog.user_id == current_user.id).first()
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout log not found.")

    log.completed = True
    if "user_notes" in log_data:
        log.user_notes = log_data["user_notes"]
    if "total_minutes" in log_data:
        log.total_minutes = int(log_data["total_minutes"])
    if "pain_reported" in log_data:
        log.pain_reported = bool(log_data["pain_reported"])
    if "pain_notes" in log_data:
        log.pain_notes = log_data["pain_notes"]

    db.commit()
    return {"message": "Workout logged as completed!", "workout_id": log.id}

@router.post("/feedback", response_model=dict)
def submit_adaptive_feedback(
    feedback: WorkoutFeedback,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Adaptive Difficulty Engine:
    Accepts 'too_easy' / 'just_right' / 'too_hard' after workout.
    Adjusts user's intensity cap and future plans accordingly within safety limits.
    """
    log = db.query(WorkoutLog).filter(WorkoutLog.id == feedback.workout_id, WorkoutLog.user_id == current_user.id).first()
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.")

    log.feedback_rating = feedback.feedback_rating
    if feedback.user_notes:
        log.user_notes = feedback.user_notes

    profile = current_user.profile
    if profile:
        if feedback.feedback_rating == "too_hard":
            if profile.intensity_cap == "high":
                profile.intensity_cap = "moderate"
            elif profile.intensity_cap == "moderate":
                profile.intensity_cap = "low"
        elif feedback.feedback_rating == "too_easy":
            if profile.age >= 18 and profile.age < 65 and profile.current_risk_level == "low":
                if profile.intensity_cap == "low":
                    profile.intensity_cap = "moderate"
                elif profile.intensity_cap == "moderate":
                    profile.intensity_cap = "high"

    db.commit()
    return {
        "message": "Feedback recorded. Future recommendations adapted.",
        "feedback_rating": feedback.feedback_rating,
        "new_intensity_cap": profile.intensity_cap if profile else None
    }

@router.get("/history", response_model=list)
def get_workout_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Fetch past completed workouts."""
    logs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == current_user.id)
        .order_by(WorkoutLog.log_date.desc())
        .limit(30)
        .all()
    )
    results = []
    for log in logs:
        plan_data = None
        try:
            plan_data = json.loads(log.plan_json)
        except Exception:
            pass
        results.append({
            "id": log.id,
            "log_date": str(log.log_date),
            "title": log.title,
            "total_minutes": log.total_minutes,
            "intensity": log.intensity,
            "completed": log.completed,
            "feedback_rating": log.feedback_rating,
            "source": log.source,
            "member_name": log.member_name,
            "plan": plan_data
        })
    return results

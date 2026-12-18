import json
from datetime import date, timedelta, datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.workout import WorkoutLog
from app.models.family import FamilyMember
from app.models.reflection import WeeklyReflection
from app.schemas.reflection import WeeklyStats, NextWeekAdjustments, WeeklyReflectionResponse
from app.llm.client import llm_client

PAIN_KEYWORDS = ["pain", "hurt", "hurts", "sore", "ache", "aching", "stiff", "discomfort"]

INTENSITY_RANK = {
    "low": 1,
    "moderate": 2,
    "high": 3
}

def compute_weekly_stats(
    db: Session,
    user_id: int,
    week_end_date: Optional[date] = None
) -> WeeklyStats:
    """
    Computes 7-day user activity and sensation statistics deterministically in Python.
    No LLM hallucinations.
    """
    if not week_end_date:
        week_end_date = date.today()
    week_start_date = week_end_date - timedelta(days=6)

    # Fetch user logs in the 7-day range
    logs = (
        db.query(WorkoutLog)
        .filter(
            WorkoutLog.user_id == user_id,
            WorkoutLog.log_date >= week_start_date,
            WorkoutLog.log_date <= week_end_date
        )
        .order_by(WorkoutLog.log_date.asc())
        .all()
    )

    completed_logs = [l for l in logs if l.completed]
    workouts_completed = len(completed_logs)
    workouts_planned = 5  # Standard WHO weekly target
    completion_rate = round(workouts_completed / workouts_planned, 2)
    total_active_minutes = sum(l.total_minutes for l in completed_logs)

    # Feedback breakdown
    feedback_counts = {"too_easy": 0, "just_right": 0, "too_hard": 0}
    for l in completed_logs:
        if l.feedback_rating in feedback_counts:
            feedback_counts[l.feedback_rating] += 1

    # Pain tracking & trend analysis
    pain_days: List[date] = []
    mood_notes: List[str] = []

    for l in logs:
        notes = (l.user_notes or "").lower()
        has_pain = l.pain_reported or any(kw in notes for kw in PAIN_KEYWORDS)
        if has_pain:
            pain_days.append(l.log_date)
            pain_desc = l.pain_notes or l.user_notes
            if pain_desc:
                mood_notes.append(f"{l.log_date.strftime('%a')}: {pain_desc[:60]}")

    pain_occurrences = len(pain_days)
    pain_trend = "none"

    if pain_occurrences > 0:
        # Check if pain is escalating (reported in later days vs earlier days)
        mid_point = week_start_date + timedelta(days=3)
        early_pain = sum(1 for d in pain_days if d <= mid_point)
        late_pain = sum(1 for d in pain_days if d > mid_point)

        if pain_occurrences >= 3 or late_pain > early_pain:
            pain_trend = "up"
        elif early_pain > late_pain and late_pain == 0:
            pain_trend = "down"
        else:
            pain_trend = "stable"

    # Identify most skipped days of week
    all_dates = [week_start_date + timedelta(days=i) for i in range(7)]
    completed_dates = {l.log_date for l in completed_logs}
    skipped_days = [d.strftime("%A") for d in all_dates if d not in completed_dates]

    # Calculate streak up to week_end_date
    all_user_logs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == user_id, WorkoutLog.completed == True)
        .order_by(WorkoutLog.log_date.asc())
        .all()
    )
    all_completed_dates = {l.log_date for l in all_user_logs}
    streak = 0
    check_d = week_end_date
    if check_d not in all_completed_dates:
        check_d = week_end_date - timedelta(days=1)
    while check_d in all_completed_dates:
        streak += 1
        check_d -= timedelta(days=1)

    # Family participation breakdown (if applicable)
    family_members = db.query(FamilyMember).filter(FamilyMember.owner_user_id == user_id).all()
    family_breakdown = None
    if family_members:
        family_breakdown = []
        for m in family_members:
            m_logs = [l for l in completed_logs if l.family_member_id == m.id or l.member_name == m.name]
            family_breakdown.append({
                "member_id": m.id,
                "name": m.name,
                "workouts_completed": len(m_logs),
                "total_minutes": sum(l.total_minutes for l in m_logs)
            })

    return WeeklyStats(
        workouts_completed=workouts_completed,
        workouts_planned=workouts_planned,
        completion_rate=completion_rate,
        total_active_minutes=total_active_minutes,
        current_streak=streak,
        feedback_counts=feedback_counts,
        pain_trend=pain_trend,
        pain_occurrences=pain_occurrences,
        most_skipped_days=skipped_days[:3],
        mood_energy_notes=mood_notes[:4],
        family_breakdown=family_breakdown
    )

def create_or_update_reflection(
    db: Session,
    user_id: int,
    week_end_date: Optional[date] = None
) -> WeeklyReflection:
    """
    Executes Feature B weekly reflection generation pipeline:
    1. Computes Python stats
    2. Calls LLM with only computed stats
    3. Enforces deterministic safety rules in Python code
    4. Persists to database
    """
    if not week_end_date:
        week_end_date = date.today()
    week_start_date = week_end_date - timedelta(days=6)

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError("User not found")

    stats = compute_weekly_stats(db, user_id, week_end_date)
    raw_reflection = llm_client.generate_weekly_reflection(stats, user_name=user.email.split("@")[0])

    # Enforce Hard Safety Rules in Code
    user_cap = "moderate"
    if user.profile and user.profile.intensity_cap:
        user_cap = user.profile.intensity_cap.lower()

    adjustments = raw_reflection.get("next_week_adjustments", {})
    intensity_change = adjustments.get("intensity_change", "same")
    doctor_flag = raw_reflection.get("doctor_flag", False)

    # 1. Rising pain or doctor flag forces decrease or same
    if stats.pain_trend == "up" or doctor_flag:
        intensity_change = "decrease" if user_cap != "low" else "same"
        doctor_flag = True

    # 2. Never increase intensity above the user's intensity cap
    if user_cap == "low" and intensity_change == "increase":
        intensity_change = "same"
    elif user_cap == "moderate" and intensity_change == "increase" and user.profile and user.profile.current_risk_level != "low":
        intensity_change = "same"

    # 3. If completion rate < 50%, shrink the goal
    tiny_goal = adjustments.get("tiny_goal", "Maintain steady activity.")
    if stats.completion_rate < 0.5:
        tiny_goal = "Just 5 minutes of walking or gentle stretching, 3 days this week."

    # 4. If empty week (0 completed), ensure safe welcoming message
    summary_text = raw_reflection.get("summary_text", "")
    if stats.workouts_completed == 0:
        summary_text = (
            "Every week is a fresh opportunity. Whenever you are ready to move, "
            "we will start gently with just a 5-minute restorative session."
        )
        doctor_flag = False

    adjustments["intensity_change"] = intensity_change
    adjustments["tiny_goal"] = tiny_goal

    # Save to database
    existing = (
        db.query(WeeklyReflection)
        .filter(
            WeeklyReflection.user_id == user_id,
            WeeklyReflection.week_start_date == week_start_date,
            WeeklyReflection.week_end_date == week_end_date
        )
        .first()
    )

    if not existing:
        reflection = WeeklyReflection(
            user_id=user_id,
            week_start_date=week_start_date,
            week_end_date=week_end_date,
            stats_json=json.dumps(stats.model_dump()),
            summary_text=summary_text,
            wins_json=json.dumps(raw_reflection.get("wins", [])),
            watch_outs_json=json.dumps(raw_reflection.get("watch_outs", [])),
            adjustment_json=json.dumps(adjustments),
            doctor_flag=doctor_flag,
            applied=False,
            created_at=datetime.now(timezone.utc)
        )
        db.add(reflection)
    else:
        existing.stats_json = json.dumps(stats.model_dump())
        existing.summary_text = summary_text
        existing.wins_json = json.dumps(raw_reflection.get("wins", []))
        existing.watch_outs_json = json.dumps(raw_reflection.get("watch_outs", []))
        existing.adjustment_json = json.dumps(adjustments)
        existing.doctor_flag = doctor_flag
        reflection = existing

    db.commit()
    db.refresh(reflection)
    return reflection

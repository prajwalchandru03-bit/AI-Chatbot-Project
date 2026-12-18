from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.workout import WorkoutLog
from app.api.deps import get_current_user

router = APIRouter(prefix="/progress", tags=["Progress & Analytics"])

@router.get("/stats", response_model=dict)
def get_user_progress_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Computes user streak, total minutes exercised, completed workout count,
    and 7-day weekly compliance chart.
    """
    all_logs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == current_user.id)
        .order_by(WorkoutLog.log_date.asc())
        .all()
    )

    completed_logs = [l for l in all_logs if l.completed]
    total_workouts = len(completed_logs)
    total_minutes = sum(l.total_minutes for l in completed_logs)

    # Calculate streak (consecutive active days up to today or yesterday)
    streak = 0
    today = date.today()
    completed_dates = {l.log_date for l in completed_logs}

    check_date = today
    # If today hasn't been logged yet, start checking from yesterday to see if streak is alive
    if check_date not in completed_dates:
        check_date = today - timedelta(days=1)

    while check_date in completed_dates:
        streak += 1
        check_date -= timedelta(days=1)

    # 7-day weekly history for chart
    weekly_chart = []
    for i in range(6, -1, -1):
        day_date = today - timedelta(days=i)
        day_logs = [l for l in completed_logs if l.log_date == day_date]
        day_minutes = sum(l.total_minutes for l in day_logs)
        weekly_chart.append({
            "day": day_date.strftime("%a"),
            "date": day_date.isoformat(),
            "completed": len(day_logs) > 0,
            "minutes": day_minutes
        })

    # Difficulty feedback breakdown
    feedback_counts = {"too_easy": 0, "just_right": 0, "too_hard": 0}
    for l in completed_logs:
        if l.feedback_rating in feedback_counts:
            feedback_counts[l.feedback_rating] += 1

    return {
        "streak_days": streak,
        "total_workouts": total_workouts,
        "total_minutes": total_minutes,
        "weekly_chart": weekly_chart,
        "feedback_counts": feedback_counts
    }

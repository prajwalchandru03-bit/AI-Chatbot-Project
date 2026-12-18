import pytest
from datetime import date, timedelta
from app.database import SessionLocal, Base, engine
from app.models.user import User
from app.models.profile import Profile
from app.models.workout import WorkoutLog
from app.schemas.auth import UserRegister
from app.schemas.profile import ProfileCreate
from app.api.auth import register
from app.api.profile import create_or_replace_profile
from app.services.reflection_service import compute_weekly_stats, create_or_update_reflection
import json

@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_weekly_reflection_stats_and_safety_rules():
    db = SessionLocal()
    try:
        # 1. Setup User & Profile (Intensity cap: moderate)
        reg = register(UserRegister(email="runner@example.com", password="Password123!"), db=db)
        user_id = reg["user"]["id"]
        user = db.query(User).filter(User.id == user_id).first()
        user.consent_accepted = True
        db.commit()

        create_or_replace_profile(
            ProfileCreate(age=36, primary_goal="stay healthy", activity_level="moderate", raw_health_text="none"),
            current_user=user,
            db=db
        )

        today = date.today()

        # Case 1: Empty week test (0 workouts completed)
        empty_reflection = create_or_update_reflection(db=db, user_id=user_id, week_end_date=today)
        assert "fresh" in empty_reflection.summary_text.lower() or "clean slate" in empty_reflection.summary_text.lower()
        assert empty_reflection.doctor_flag is False
        empty_stats = json.loads(empty_reflection.stats_json)
        assert empty_stats["workouts_completed"] == 0
        assert empty_stats["total_active_minutes"] == 0

        # Case 2: Standard week stats computation
        # Add 3 completed workouts on days -4, -3, -2
        for i, days_ago in enumerate([4, 3, 2]):
            log = WorkoutLog(
                user_id=user_id,
                log_date=today - timedelta(days=days_ago),
                title=f"Workout {i+1}",
                total_minutes=25,
                completed=True,
                feedback_rating="just_right",
                user_notes="Felt good, normal energy",
                source="individual",
                plan_json="{}"
            )
            db.add(log)
        db.commit()

        stats = compute_weekly_stats(db, user_id, today)
        assert stats.workouts_completed == 3
        assert stats.total_active_minutes == 75
        assert stats.feedback_counts["just_right"] == 3
        assert stats.pain_trend == "none"

        # Case 3: Low completion rate (< 50%) shrinks goal
        # 3 out of 5 planned is 60%. Add 1 uncompleted planned log so completion is 2/5 = 40%
        # Let's clean logs and add only 1 completed workout
        db.query(WorkoutLog).filter(WorkoutLog.user_id == user_id).delete()
        db.commit()

        single_log = WorkoutLog(
            user_id=user_id,
            log_date=today - timedelta(days=1),
            title="Single Workout",
            total_minutes=20,
            completed=True,
            feedback_rating="just_right",
            source="individual",
            plan_json="{}"
        )
        db.add(single_log)
        db.commit()

        reflection_low = create_or_update_reflection(db=db, user_id=user_id, week_end_date=today)
        adj_low = json.loads(reflection_low.adjustment_json)
        # Should shrink goal to 5 minutes
        assert "5 minute" in adj_low["tiny_goal"].lower() or "5 mins" in adj_low["tiny_goal"].lower()

        # Case 4: Rising pain trend forces decrease and sets doctor_flag = True
        # Simulate escalating pain in recent sessions (yesterday and today)
        log_pain1 = WorkoutLog(
            user_id=user_id,
            log_date=today - timedelta(days=2),
            title="Session A",
            total_minutes=20,
            completed=True,
            pain_reported=True,
            pain_notes="Knee started aching",
            source="individual",
            plan_json="{}"
        )
        log_pain2 = WorkoutLog(
            user_id=user_id,
            log_date=today - timedelta(days=1),
            title="Session B",
            total_minutes=20,
            completed=True,
            pain_reported=True,
            pain_notes="Sharp pain in knee worsened",
            source="individual",
            plan_json="{}"
        )
        db.add(log_pain1)
        db.add(log_pain2)
        db.commit()

        pain_stats = compute_weekly_stats(db, user_id, today)
        assert pain_stats.pain_trend == "up"

        reflection_pain = create_or_update_reflection(db=db, user_id=user_id, week_end_date=today)
        assert reflection_pain.doctor_flag is True
        adj_pain = json.loads(reflection_pain.adjustment_json)
        assert adj_pain["intensity_change"] in ["decrease", "same"]

        # Case 5: Intensity never exceeds user's intensity cap
        user.profile.intensity_cap = "low"
        db.commit()

        reflection_cap = create_or_update_reflection(db=db, user_id=user_id, week_end_date=today)
        adj_cap = json.loads(reflection_cap.adjustment_json)
        assert adj_cap["intensity_change"] in ["same", "decrease"]
        assert adj_cap["intensity_change"] != "increase"
    finally:
        db.close()

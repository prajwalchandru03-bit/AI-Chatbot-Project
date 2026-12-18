import pytest
from app.database import SessionLocal, Base, engine
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin, ConsentRequest
from app.schemas.profile import ProfileCreate
from app.schemas.workout import WorkoutFeedback, PreWorkoutCheckRequest
from app.schemas.chat import ChatMessageCreate
from app.api.auth import register, login, get_me, delete_my_data
from app.api.profile import accept_consent, get_user_profile, create_or_replace_profile
from app.api.workout import generate_workout, log_workout_completion, submit_adaptive_feedback, get_today_workout
from app.api.progress import get_user_progress_stats
from app.api.chat import send_chat_message, pre_workout_checkin
from app.services.pdf_service import generate_doctor_summary_pdf

@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_full_api_workflow():
    db = SessionLocal()
    try:
        # 1. Register
        reg_res = register(
            UserRegister(email="sarah.athlete@example.com", password="SecurePassword123!"),
            db=db
        )
        assert "access_token" in reg_res
        user_id = reg_res["user"]["id"]
        current_user = db.query(User).filter(User.id == user_id).first()
        assert current_user is not None

        # 2. Login
        login_res = login(
            UserLogin(email="sarah.athlete@example.com", password="SecurePassword123!"),
            db=db
        )
        assert "access_token" in login_res

        # 3. Accept Consent
        consent_res = accept_consent(ConsentRequest(accepted=True), current_user=current_user, db=db)
        assert consent_res["consent_accepted"] is True
        assert current_user.consent_accepted is True

        # 4. Onboarding Profile Creation with Open Health Description
        profile_in = ProfileCreate(
            age=45,
            sex="female",
            height_cm=168.0,
            weight_kg=64.0,
            activity_level="moderate",
            primary_goal="build strength",
            minutes_available=30,
            equipment="home",
            raw_health_text="I have mild knee pain when doing deep squats, doctor said to avoid jumping.",
            doctor_clearance_confirmed=True,
            preferred_language="en"
        )
        profile_res = create_or_replace_profile(profile_in, current_user=current_user, db=db)
        assert profile_res["safety_status"] == "safe"
        assert profile_res["intensity_cap"] in ["low", "moderate"]
        assert current_user.profile.raw_health_text == profile_in.raw_health_text

        # 5. Generate Workout Plan
        gen_res = generate_workout(context_notes="Ready to exercise", current_user=current_user, db=db)
        assert gen_res["status"] == "success"
        plan = gen_res["plan"]
        assert plan["title"]
        assert len(plan["main_set"]) > 0
        assert "general wellness guidance" in plan["disclaimer"].lower()

        # 6. Pre-workout Check-in
        check_res = pre_workout_checkin(
            PreWorkoutCheckRequest(pain=False, dizziness=False, energy_level="normal"),
            current_user=current_user,
            db=db
        )
        assert check_res["status"] == "ready"

        # 7. Log Workout Completion and Submit Adaptive Feedback
        workout_id = gen_res["workout_id"]
        log_res = log_workout_completion(
            {"workout_id": workout_id, "total_minutes": 30, "user_notes": "Great session, knee felt fine."},
            current_user=current_user,
            db=db
        )
        assert log_res["workout_id"] == workout_id

        feedback_res = submit_adaptive_feedback(
            WorkoutFeedback(workout_id=workout_id, feedback_rating="too_easy", user_notes="Can do more reps."),
            current_user=current_user,
            db=db
        )
        assert feedback_res["feedback_rating"] == "too_easy"

        # 8. Check Progress Stats & Streak
        stats = get_user_progress_stats(current_user=current_user, db=db)
        assert stats["total_workouts"] == 1
        assert stats["total_minutes"] == 30
        assert stats["streak_days"] >= 1
        assert len(stats["weekly_chart"]) == 7

        # 9. Conversational Adaptation
        chat_res = send_chat_message(
            ChatMessageCreate(content="I only have 10 minutes today, please adapt."),
            current_user=current_user,
            db=db
        )
        assert "10-minute" in chat_res["content"] or "10 minute" in chat_res["content"]
        assert chat_res["plan_payload"] is not None

        # 10. Generate Doctor Summary PDF
        pdf_bytes = generate_doctor_summary_pdf(
            user_email=current_user.email,
            profile_data={
                "age": current_user.profile.age,
                "sex": current_user.profile.sex,
                "activity_level": current_user.profile.activity_level,
                "primary_goal": current_user.profile.primary_goal,
                "current_risk_level": current_user.profile.current_risk_level,
                "intensity_cap": current_user.profile.intensity_cap,
                "doctor_clearance_confirmed": current_user.profile.doctor_clearance_confirmed,
                "raw_health_text": current_user.profile.raw_health_text
            },
            extracted_conditions={"conditions": ["knee pain"], "doctor_restrictions": ["avoid deep squats"]},
            current_plan=plan,
            recent_logs=[{"log_date": "2026-11-23", "title": plan["title"], "completed": True, "feedback_rating": "too_easy"}]
        )
        assert len(pdf_bytes) > 1000
        assert pdf_bytes.startswith(b"%PDF")

        # 11. Delete My Data Privacy Compliance
        del_res = delete_my_data(current_user=current_user, db=db)
        assert "permanently deleted" in del_res["message"]

        # Verify user is purged
        deleted_user = db.query(User).filter(User.id == user_id).first()
        assert deleted_user is None
    finally:
        db.close()

import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.database import get_db
from app.models.user import User
from app.models.profile import Profile
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse
from app.schemas.auth import ConsentRequest
from app.api.deps import get_current_user
from app.llm.client import llm_client
from app.safety.rules import evaluate_safety
from app.core.sanitization import sanitize_user_input, detect_prompt_injection

router = APIRouter(prefix="/profile", tags=["Profile & Onboarding"])

@router.post("/consent", status_code=status.HTTP_200_OK)
def accept_consent(
    consent: ConsentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record acceptance of mandatory medical disclaimer."""
    current_user.consent_accepted = consent.accepted
    current_user.consent_timestamp = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Consent recorded successfully.", "consent_accepted": current_user.consent_accepted}

@router.get("", response_model=dict)
def get_user_profile(current_user: User = Depends(get_current_user)):
    """Retrieve the current user's profile and decrypted health status."""
    profile = current_user.profile
    if not profile:
        return {"has_profile": False, "profile": None}

    extracted_dict = {}
    if profile.extracted_conditions_json:
        try:
            extracted_dict = json.loads(profile.extracted_conditions_json)
        except Exception:
            extracted_dict = {}

    return {
        "has_profile": True,
        "profile": {
            "id": profile.id,
            "user_id": profile.user_id,
            "age": profile.age,
            "sex": profile.sex,
            "height_cm": profile.height_cm,
            "weight_kg": profile.weight_kg,
            "activity_level": profile.activity_level,
            "primary_goal": profile.primary_goal,
            "minutes_available": profile.minutes_available,
            "equipment": profile.equipment,
            "raw_health_text": profile.raw_health_text,
            "current_risk_level": profile.current_risk_level,
            "intensity_cap": profile.intensity_cap,
            "doctor_clearance_confirmed": profile.doctor_clearance_confirmed,
            "preferred_language": profile.preferred_language,
            "extracted_conditions": extracted_dict
        }
    }

@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_or_replace_profile(
    profile_in: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Onboarding Profile Submission (Step 2 & Step 3):
    1. Sanitizes open-text health description.
    2. Runs LLM Call #1: Condition Extraction.
    3. Executes Deterministic Safety Rule Engine.
    4. Encrypts sensitive health data at rest.
    5. Saves Profile and returns clinical status.
    """
    if not current_user.consent_accepted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consent must be accepted before setting up health profile."
        )

    # 1. Sanitize user text and detect injection
    cleaned_health_text = sanitize_user_input(profile_in.raw_health_text or "none")
    is_injection, _ = detect_prompt_injection(cleaned_health_text)
    if is_injection:
        cleaned_health_text = "none"

    # 2. LLM Call #1: Condition Extraction
    extraction_result = llm_client.extract_conditions(cleaned_health_text)

    # 3. Rule-Based Safety Evaluation
    safety_eval = evaluate_safety(
        user_text=cleaned_health_text,
        extraction=extraction_result,
        age=profile_in.age,
        doctor_clearance_confirmed=profile_in.doctor_clearance_confirmed
    )

    # 4. Check if existing profile
    profile = current_user.profile
    if not profile:
        profile = Profile(user_id=current_user.id, age=profile_in.age)
        db.add(profile)

    # Update demographics
    profile.age = profile_in.age
    profile.sex = profile_in.sex
    profile.height_cm = profile_in.height_cm
    profile.weight_kg = profile_in.weight_kg
    profile.activity_level = profile_in.activity_level
    profile.primary_goal = profile_in.primary_goal
    profile.minutes_available = profile_in.minutes_available
    profile.equipment = profile_in.equipment
    profile.preferred_language = profile_in.preferred_language
    profile.doctor_clearance_confirmed = profile_in.doctor_clearance_confirmed

    # Set encrypted health fields
    profile.raw_health_text = cleaned_health_text
    profile.extracted_conditions_json = json.dumps(extraction_result.model_dump())

    # Set clinical safety status
    profile.current_risk_level = extraction_result.risk_level
    profile.intensity_cap = safety_eval["intensity_cap"]
    profile.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(profile)

    return {
        "message": "Profile created and health conditions evaluated.",
        "profile_id": profile.id,
        "safety_status": safety_eval["status"],
        "safety_message": safety_eval["message"],
        "intensity_cap": safety_eval["intensity_cap"],
        "extracted_conditions": extraction_result.model_dump()
    }

@router.put("", response_model=dict)
def update_profile(
    profile_update: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update profile fields (e.g. toggling doctor clearance, language, available time)."""
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    update_dict = profile_update.model_dump(exclude_unset=True)
    
    # Re-evaluate safety if health text or clearance changed
    re_eval_needed = False
    if "raw_health_text" in update_dict and update_dict["raw_health_text"]:
        cleaned = sanitize_user_input(update_dict["raw_health_text"])
        profile.raw_health_text = cleaned
        extraction = llm_client.extract_conditions(cleaned)
        profile.extracted_conditions_json = json.dumps(extraction.model_dump())
        profile.current_risk_level = extraction.risk_level
        re_eval_needed = True

    if "doctor_clearance_confirmed" in update_dict:
        profile.doctor_clearance_confirmed = update_dict["doctor_clearance_confirmed"]
        re_eval_needed = True

    for field, val in update_dict.items():
        if field not in ["raw_health_text", "doctor_clearance_confirmed"] and hasattr(profile, field):
            setattr(profile, field, val)

    if re_eval_needed:
        from app.schemas.extraction import HealthExtractionResult
        extracted = {}
        try:
            extracted = json.loads(profile.extracted_conditions_json or "{}")
        except Exception:
            pass
        ext_res = HealthExtractionResult(**extracted) if extracted else HealthExtractionResult()
        safety = evaluate_safety(
            user_text=profile.raw_health_text,
            extraction=ext_res,
            age=profile.age,
            doctor_clearance_confirmed=profile.doctor_clearance_confirmed
        )
        profile.intensity_cap = safety["intensity_cap"]

    profile.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)

    return {"message": "Profile updated successfully.", "intensity_cap": profile.intensity_cap}

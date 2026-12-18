import json
from datetime import date, datetime, timezone
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.family import FamilyMember
from app.models.workout import WorkoutLog
from app.schemas.family import (
    FamilyMemberCreate, FamilyMemberUpdate, FamilyMemberResponse,
    FamilyPlanRequest, FamilyPlanResponse, PerMemberVersion, FamilySharedLogRequest
)
from app.schemas.extraction import HealthExtractionResult
from app.schemas.workout import WorkoutPlan, ExerciseItem
from app.api.deps import get_current_user
from app.llm.client import llm_client
from app.safety.rules import evaluate_safety, calculate_intensity_and_restrictions, check_raw_text_for_red_flags
from app.safety.post_filter import filter_exercise_item
from app.core.sanitization import sanitize_user_input, detect_prompt_injection

router = APIRouter(prefix="/family", tags=["Family Mode"])

MAX_FAMILY_MEMBERS = 8
INTENSITY_RANK = {"low": 1, "moderate": 2, "high": 3}

@router.get("/members", response_model=List[FamilyMemberResponse])
def get_family_members(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all family members registered under the current account."""
    members = db.query(FamilyMember).filter(FamilyMember.owner_user_id == current_user.id).all()
    results = []
    for m in members:
        health_dict = None
        if m.health_notes_json:
            try:
                health_dict = json.loads(m.health_notes_json)
            except Exception:
                pass
        results.append(
            FamilyMemberResponse(
                id=m.id,
                owner_user_id=m.owner_user_id,
                name=m.name,
                age=m.age,
                sex=m.sex,
                activity_level=m.activity_level,
                raw_health_text=m.raw_health_text,
                risk_level=m.risk_level,
                intensity_cap=m.intensity_cap,
                doctor_clearance_confirmed=m.doctor_clearance_confirmed,
                health_notes=health_dict,
                created_at=m.created_at
            )
        )
    return results

@router.post("/members", response_model=FamilyMemberResponse, status_code=status.HTTP_201_CREATED)
def add_family_member(
    member_in: FamilyMemberCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Add a new family member (Max 8 per account).
    Reuses existing condition extraction and safety rules on open health text.
    """
    existing_count = db.query(FamilyMember).filter(FamilyMember.owner_user_id == current_user.id).count()
    if existing_count >= MAX_FAMILY_MEMBERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Family account limit reached (Maximum {MAX_FAMILY_MEMBERS} members allowed)."
        )

    # 1. Scan for red flag symptoms prior to prompt-injection cleansing
    raw_input = member_in.raw_health_text or "none"
    has_red_flag, symptom = check_raw_text_for_red_flags(raw_input)

    # 2. Sanitize input
    cleaned_text = sanitize_user_input(raw_input)
    is_injection, _ = detect_prompt_injection(cleaned_text)
    if is_injection:
        if has_red_flag:
            cleaned_text = f"Emergency symptom noted: {symptom}"
        else:
            cleaned_text = "none"

    # Reuse LLM Call #1: Condition Extraction
    extraction = llm_client.extract_conditions(cleaned_text)
    if has_red_flag:
        extraction.red_flag = True

    # Evaluate Safety
    safety = evaluate_safety(
        user_text=cleaned_text,
        extraction=extraction,
        age=member_in.age,
        doctor_clearance_confirmed=member_in.doctor_clearance_confirmed
    )

    member = FamilyMember(
        owner_user_id=current_user.id,
        name=member_in.name.strip(),
        age=member_in.age,
        sex=member_in.sex,
        activity_level=member_in.activity_level,
        risk_level=extraction.risk_level if not has_red_flag else "high",
        intensity_cap=safety["intensity_cap"],
        doctor_clearance_confirmed=member_in.doctor_clearance_confirmed,
        created_at=datetime.now(timezone.utc)
    )
    # Encrypt sensitive fields
    member.raw_health_text = cleaned_text
    member.health_notes_json = json.dumps(extraction.model_dump())

    db.add(member)
    db.commit()
    db.refresh(member)

    return FamilyMemberResponse(
        id=member.id,
        owner_user_id=member.owner_user_id,
        name=member.name,
        age=member.age,
        sex=member.sex,
        activity_level=member.activity_level,
        raw_health_text=member.raw_health_text,
        risk_level=member.risk_level,
        intensity_cap=member.intensity_cap,
        doctor_clearance_confirmed=member.doctor_clearance_confirmed,
        health_notes=extraction.model_dump(),
        created_at=member.created_at
    )

@router.put("/members/{member_id}", response_model=FamilyMemberResponse)
def update_family_member(
    member_id: int,
    update_in: FamilyMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update family member profile or health descriptions."""
    member = db.query(FamilyMember).filter(
        FamilyMember.id == member_id,
        FamilyMember.owner_user_id == current_user.id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Family member not found.")

    update_dict = update_in.model_dump(exclude_unset=True)

    if "name" in update_dict and update_dict["name"]:
        member.name = update_dict["name"].strip()
    if "age" in update_dict and update_dict["age"] is not None:
        member.age = update_dict["age"]
    if "sex" in update_dict:
        member.sex = update_dict["sex"]
    if "activity_level" in update_dict:
        member.activity_level = update_dict["activity_level"]
    if "doctor_clearance_confirmed" in update_dict:
        member.doctor_clearance_confirmed = update_dict["doctor_clearance_confirmed"]

    if "raw_health_text" in update_dict and update_dict["raw_health_text"] is not None:
        raw_input = update_dict["raw_health_text"]
        has_red_flag, symptom = check_raw_text_for_red_flags(raw_input)
        cleaned = sanitize_user_input(raw_input)
        is_inj, _ = detect_prompt_injection(cleaned)
        if is_inj:
            cleaned = f"Emergency symptom: {symptom}" if has_red_flag else "none"
        member.raw_health_text = cleaned
        extraction = llm_client.extract_conditions(cleaned)
        if has_red_flag:
            extraction.red_flag = True
        member.health_notes_json = json.dumps(extraction.model_dump())
        member.risk_level = extraction.risk_level if not has_red_flag else "high"

    # Re-evaluate safety
    ext_data = {}
    if member.health_notes_json:
        try:
            ext_data = json.loads(member.health_notes_json)
        except Exception:
            pass
    extraction_obj = HealthExtractionResult(**ext_data) if ext_data else HealthExtractionResult()
    safety = evaluate_safety(
        user_text=member.raw_health_text,
        extraction=extraction_obj,
        age=member.age,
        doctor_clearance_confirmed=member.doctor_clearance_confirmed
    )
    member.intensity_cap = safety["intensity_cap"]

    db.commit()
    db.refresh(member)

    return FamilyMemberResponse(
        id=member.id,
        owner_user_id=member.owner_user_id,
        name=member.name,
        age=member.age,
        sex=member.sex,
        activity_level=member.activity_level,
        raw_health_text=member.raw_health_text,
        risk_level=member.risk_level,
        intensity_cap=member.intensity_cap,
        doctor_clearance_confirmed=member.doctor_clearance_confirmed,
        health_notes=ext_data,
        created_at=member.created_at
    )

@router.delete("/members/{member_id}", status_code=status.HTTP_200_OK)
def delete_family_member(
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Privacy action: Permanently deletes a family member's records and health notes."""
    member = db.query(FamilyMember).filter(
        FamilyMember.id == member_id,
        FamilyMember.owner_user_id == current_user.id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="Family member not found.")

    db.delete(member)
    db.commit()
    return {"message": f"Data for family member {member.name} permanently deleted."}

@router.post("/plan", response_model=FamilyPlanResponse)
def generate_family_plan(
    plan_req: FamilyPlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generates a synchronized family workout plan:
    1. Runs safety module on each selected member.
    2. Excludes members with red_flags or uncleared high-risk with gentle explanations.
    3. Computes group constraints (lowest intensity cap, union of avoided movements, age-based policies).
    4. Generates shared activity and personal adaptations.
    5. Post-filters every member version.
    """
    members = db.query(FamilyMember).filter(
        FamilyMember.id.in_(plan_req.member_ids),
        FamilyMember.owner_user_id == current_user.id
    ).all()

    if not members:
        raise HTTPException(status_code=400, detail="No valid family members selected.")

    participating: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []
    group_caps = []
    group_avoided = set()

    for m in members:
        ext_data = {}
        if m.health_notes_json:
            try:
                ext_data = json.loads(m.health_notes_json)
            except Exception:
                pass
        extraction = HealthExtractionResult(**ext_data) if ext_data else HealthExtractionResult()

        safety = evaluate_safety(
            user_text=m.raw_health_text,
            extraction=extraction,
            age=m.age,
            doctor_clearance_confirmed=m.doctor_clearance_confirmed
        )

        if safety["status"] == "emergency_halt":
            excluded.append({
                "member_id": m.id,
                "name": m.name,
                "reason": (
                    f"{m.name} has reported symptoms (such as chest discomfort, dizziness, or shortness of breath). "
                    "For their safety, they are excluded from the shared routine. We recommend resting and consulting a doctor."
                )
            })
        elif safety["status"] == "clearance_required":
            excluded.append({
                "member_id": m.id,
                "name": m.name,
                "reason": (
                    f"{m.name} has a high-risk health condition without confirmed medical clearance. "
                    "They should not participate in standard group activities until their physician provides clearance. "
                    "They are welcome to sit with the family and perform gentle breathing."
                )
            })
        else:
            participating.append({
                "id": m.id,
                "name": m.name,
                "age": m.age,
                "intensity_cap": safety["intensity_cap"],
                "avoided_movements": safety["avoided_movements"],
                "age_category": safety["age_category"]
            })
            group_caps.append(safety["intensity_cap"])
            group_avoided.update(safety["avoided_movements"])

    if not participating:
        raise HTTPException(
            status_code=400,
            detail="All selected family members were excluded due to health safety restrictions."
        )

    lowest_cap = min(group_caps, key=lambda c: INTENSITY_RANK.get(c, 2))

    has_children = any(p["age"] < 18 for p in participating)
    has_seniors = any(p["age"] >= 65 for p in participating)

    if has_children:
        group_avoided.update(["heavy barbell deadlift", "heavy max-effort squat", "1rm lifting"])
    if has_seniors:
        group_avoided.update(["box jumps", "burpees", "sprints", "plyometrics"])
        if lowest_cap == "high":
            lowest_cap = "moderate"

    user_lang = current_user.profile.preferred_language if current_user.profile else "en"
    raw_family_plan = llm_client.generate_family_plan(
        participating_members=participating,
        group_intensity_cap=lowest_cap,
        group_avoided_movements=list(group_avoided),
        total_minutes=plan_req.total_minutes,
        lang=user_lang
    )

    clean_versions = []
    avoided_set = {m.lower().strip() for m in group_avoided if m}

    for pv in raw_family_plan.get("per_member_versions", []):
        m_id = pv.get("member_id", 0)
        m_info = next((p for p in participating if p["id"] == m_id), participating[0] if participating else None)
        m_name = pv.get("member_name", m_info["name"] if m_info else "Member")

        role_text = pv.get("role_or_version", "Active participant")
        easier = pv.get("easier_option", "Take rest breaks as needed")
        harder = pv.get("harder_option", "Increase movement range")
        note = pv.get("safety_note", "Move comfortably")

        for forbidden in avoided_set:
            if forbidden in role_text.lower():
                role_text = "Seated or low-impact rhythm builder"
            if forbidden in harder.lower():
                harder = "Hold balance for 3 seconds"

        clean_versions.append(
            PerMemberVersion(
                member_id=m_id,
                member_name=m_name,
                role_or_version=role_text,
                easier_option=easier,
                harder_option=harder,
                safety_note=note
            )
        )

    return FamilyPlanResponse(
        title=raw_family_plan.get("title", "FitGuide Shared Family Activity"),
        total_minutes=plan_req.total_minutes,
        shared_activity_steps=raw_family_plan.get("shared_activity_steps", []),
        per_member_versions=clean_versions,
        fun_challenge=raw_family_plan.get("fun_challenge", "Complete the full activity together as a team!"),
        stop_if=raw_family_plan.get("stop_if", [
            "Any member experiences dizziness, lightheadedness, or sudden breathlessness",
            "Any sharp joint pain during movement"
        ]),
        participating_members=participating,
        excluded_members=excluded
    )

@router.post("/log-shared", response_model=dict)
def log_shared_family_workout(
    req: FamilySharedLogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Records a completed workout for the account owner AND every participating
    family member, tagged source='family'.
    """
    today = date.today()
    members = db.query(FamilyMember).filter(
        FamilyMember.id.in_(req.participating_member_ids),
        FamilyMember.owner_user_id == current_user.id
    ).all()

    owner_log = WorkoutLog(
        user_id=current_user.id,
        log_date=today,
        title=f"[Family] {req.plan_title}",
        total_minutes=req.total_minutes,
        intensity="moderate",
        plan_json=json.dumps({"title": req.plan_title, "shared": True}),
        completed=True,
        feedback_rating="just_right",
        user_notes=req.user_notes or "Completed family shared workout session.",
        source="family",
        member_name="Account Owner"
    )
    db.add(owner_log)

    for m in members:
        member_log = WorkoutLog(
            user_id=current_user.id,
            family_member_id=m.id,
            member_name=m.name,
            log_date=today,
            title=f"[Family] {req.plan_title}",
            total_minutes=req.total_minutes,
            intensity=m.intensity_cap,
            plan_json=json.dumps({"title": req.plan_title, "member": m.name}),
            completed=True,
            feedback_rating="just_right",
            user_notes=f"Completed together with family. Duration: {req.total_minutes}m.",
            source="family"
        )
        db.add(member_log)

    db.commit()
    return {
        "message": f"Successfully logged workout for {len(members) + 1} participating participants!",
        "logged_count": len(members) + 1
    }

import re
from typing import List, Dict, Tuple, Optional, Set
from app.schemas.extraction import HealthExtractionResult
from app.safety.blacklist import AVOIDED_MOVEMENTS_BY_CONDITION

# Red flag emergency symptom patterns
RED_FLAG_PATTERNS = [
    r"\bchest\s+pain\b",
    r"\bchest\s+tight(ness)?\b",
    r"\bchest\s+feels?\s+tight\b",
    r"\bchest\s+pressure\b",
    r"\bfaint(ing|ed)?\b",
    r"\bpassed\s+out\b",
    r"\bblack(ing)?\s*out\b",
    r"\bsevere\s+breathless(ness)?\b",
    r"\bshort(ness)?\s+of\s+breath\s+(at\s+rest|sudden|severe)\b",
    r"\bdizz(y|iness)\s+during\s+(activity|exercise|workout|walking)\b",
    r"\bsudden\s+severe\s+headache\b",
    r"\bnumb(ness)?\s+(in\s+)?(arm|arms|face|leg|legs)\b",
    r"\bheart\s+palpitations?\s+(with\s+dizziness|severe)\b",
    r"\bcoughing\s+up\s+blood\b"
]

COMPILED_RED_FLAGS = [re.compile(p, re.IGNORECASE) for p in RED_FLAG_PATTERNS]

EMERGENCY_HALT_MESSAGE = (
    "⚠️ MEDICAL ALERT: Based on what you've described (such as chest discomfort, fainting, "
    "shortness of breath, or numbness), you should NOT exercise right now. Please stop all physical "
    "activity immediately, sit down in a safe and comfortable position, and seek medical attention. "
    "If your symptoms are severe, sudden, or persistent, contact your local emergency services (such as 911 / 112) immediately."
)

DOCTOR_CLEARANCE_REQUIRED_MESSAGE = (
    "⚠️ DOCTOR CLEARANCE REQUIRED: Because you have mentioned a high-risk health condition or recent surgery, "
    "medical clearance from your doctor or cardiologist is required before engaging in structured exercise. "
    "Until your physician has provided clearance, only gentle walking and deep breathing/stretching are recommended. "
    "If you have already received official clearance from your doctor, please confirm by toggling 'Doctor Clearance Confirmed' in your profile."
)

PREGNANCY_GUIDANCE_MESSAGE = (
    "🤰 PREGNANCY CARE GUIDANCE: Physical activity during pregnancy should be gentle, low-impact, "
    "and cleared by your obstetrician or midwife. Strenuous exertion, heavy lifting, lying flat on your back (supine) "
    "after the first trimester, or movements risking abdominal impact must be avoided. "
    "We have capped your recommendations to gentle walking, pelvic floor awareness, and light supported mobility."
)

INTENSITY_RANK = {
    "low": 1,
    "moderate": 2,
    "high": 3
}

def check_raw_text_for_red_flags(text: str) -> Tuple[bool, str]:
    """
    Scans raw text for emergency symptoms (including symptoms described instead of diagnosis).
    Returns (has_red_flag, matching_symptom).
    """
    if not text:
        return False, ""
    
    for pattern in COMPILED_RED_FLAGS:
        match = pattern.search(text)
        if match:
            return True, match.group(0)
    return False, ""

def is_pregnancy_mentioned(text: str, conditions: List[str]) -> bool:
    """Checks if pregnancy is mentioned in text or extracted conditions."""
    combined = (text or "").lower() + " " + " ".join(c.lower() for c in conditions)
    return bool(re.search(r"\bpregnan(t|cy)\b|\btrimester\b|\bpostpartum\b", combined))

def evaluate_safety(
    user_text: str,
    extraction: HealthExtractionResult,
    age: int,
    doctor_clearance_confirmed: bool = False
) -> Dict:
    """
    Master safety evaluation rule engine.
    Runs completely in Python code.
    Returns:
    {
        "status": "emergency_halt" | "clearance_required" | "follow_up_required" | "safe",
        "message": str,
        "intensity_cap": "low" | "moderate" | "high",
        "avoided_movements": List[str],
        "is_pregnancy": bool,
        "age_category": "child" | "adult" | "senior",
        "notes": List[str]
    }
    """
    notes = []
    
    # 1. Red flag check on raw text or extraction
    has_text_red_flag, symptom = check_raw_text_for_red_flags(user_text)
    if extraction.red_flag or has_text_red_flag:
        return {
            "status": "emergency_halt",
            "message": EMERGENCY_HALT_MESSAGE,
            "intensity_cap": "low",
            "avoided_movements": ["all"],
            "is_pregnancy": False,
            "age_category": get_age_category(age),
            "notes": [f"Emergency symptom detected: {symptom or 'Red flag flagged in extraction'}"]
        }

    # 2. Check pregnancy
    pregnancy = is_pregnancy_mentioned(user_text, extraction.conditions)
    if pregnancy:
        notes.append("Pregnancy detected - restricted to low-intensity physician-approved exercise.")

    # 3. Age bracket evaluation
    age_category = get_age_category(age)
    if age_category == "child":
        notes.append("Child/Adolescent (5-17): Play-based, max 60 min/day, no max-effort heavy lifting.")
    elif age_category == "senior":
        notes.append("Senior (65+): Low-impact balance, fall prevention, and chair options enforced.")

    # 4. High-risk evaluation & Doctor clearance
    is_high_risk = extraction.risk_level == "high"
    # Also check if user has high-risk conditions like heart attack, bypass, hernia, stent
    cardio_risk_regex = re.compile(r"\b(bypass|stent|heart\s+attack|angina|aneurysm|congestive|stroke)\b", re.IGNORECASE)
    if cardio_risk_regex.search(user_text) or any(cardio_risk_regex.search(c) for c in extraction.conditions):
        is_high_risk = True

    if is_high_risk and not doctor_clearance_confirmed and extraction.doctor_clearance != "yes":
        return {
            "status": "clearance_required",
            "message": DOCTOR_CLEARANCE_REQUIRED_MESSAGE,
            "intensity_cap": "low",
            "avoided_movements": ["high_impact", "heavy_lifting", "sprints", "valsalva"],
            "is_pregnancy": pregnancy,
            "age_category": age_category,
            "notes": ["High-risk condition requires physician clearance. Gentle walking & breathing only."]
        }

    # 5. Vague / Unknown input evaluation
    if extraction.risk_level == "unknown" and extraction.needs_follow_up and extraction.follow_up_question:
        return {
            "status": "follow_up_required",
            "message": extraction.follow_up_question,
            "intensity_cap": "low",
            "avoided_movements": ["high_impact"],
            "is_pregnancy": pregnancy,
            "age_category": age_category,
            "notes": ["Follow-up question required to clarify vague condition."]
        }

    # 6. Multi-Condition Union & Intensity Cap Calculation
    intensity_cap, avoided = calculate_intensity_and_restrictions(
        extraction=extraction,
        age_category=age_category,
        is_pregnancy=pregnancy
    )

    return {
        "status": "safe",
        "message": "Safety evaluation passed.",
        "intensity_cap": intensity_cap,
        "avoided_movements": list(avoided),
        "is_pregnancy": pregnancy,
        "age_category": age_category,
        "notes": notes
    }

def get_age_category(age: int) -> str:
    if age < 18:
        return "child"
    elif age >= 65:
        return "senior"
    return "adult"

def calculate_intensity_and_restrictions(
    extraction: HealthExtractionResult,
    age_category: str,
    is_pregnancy: bool
) -> Tuple[str, Set[str]]:
    """
    Applies the strictest intensity cap and the union of all avoided movements.
    """
    caps = ["high"]
    avoided: Set[str] = set()

    # Age constraints
    if age_category == "child":
        caps.append("moderate")
        avoided.update(["heavy barbell deadlift", "heavy max-effort squat", "1rm lifting", "powerlifting"])
    elif age_category == "senior":
        caps.append("moderate")
        avoided.update(["box jumps", "burpees", "sprints", "plyometrics", "high-impact jumping"])

    # Pregnancy constraints
    if is_pregnancy:
        caps.append("low")
        avoided.update(AVOIDED_MOVEMENTS_BY_CONDITION["pregnancy"])

    # Extraction severity constraints
    if extraction.severity == "severe":
        caps.append("low")
    elif extraction.severity == "moderate":
        caps.append("moderate")

    # Union of condition restrictions
    extracted_lower = [c.lower() for c in extraction.conditions]
    body_areas_lower = [b.lower() for b in extraction.body_areas]
    
    for cond_key, movements in AVOIDED_MOVEMENTS_BY_CONDITION.items():
        if any(cond_key in c for c in extracted_lower) or any(cond_key in b for b in body_areas_lower):
            avoided.update(movements)
            if cond_key in ["hypertension", "high blood pressure", "cardiovascular", "heart"]:
                caps.append("moderate")
            elif cond_key in ["knee pain", "osteoarthritis"]:
                caps.append("moderate")

    # Include explicit doctor restrictions
    for restriction in extraction.doctor_restrictions:
        avoided.add(restriction.lower().strip())
        caps.append("moderate")

    # Find strictest cap (minimum rank)
    strictest_cap = min(caps, key=lambda c: INTENSITY_RANK.get(c, 2))
    return strictest_cap, avoided

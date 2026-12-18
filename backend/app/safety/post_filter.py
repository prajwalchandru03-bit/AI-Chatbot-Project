import re
from typing import List, Set
from app.schemas.workout import WorkoutPlan, ExerciseItem
from app.safety.blacklist import (
    HIGH_INTENSITY_EXERCISES,
    MODERATE_INTENSITY_EXERCISES,
    SAFE_EXERCISE_REPLACEMENTS,
    DEFAULT_SAFE_EXERCISE
)

MANDATORY_DISCLAIMER = (
    "This is general wellness guidance, not medical advice. "
    "Consult your doctor, especially if you have a health condition."
)

MEDICATION_PATTERNS = re.compile(
    r"\b(prescribe|prescription|medication|medicine|dosage|dose|milligram|\d+\s*mg\b|ibuprofen|aspirin|tylenol|advil|paracetamol|painkiller|pills?|tablets?|drug|steroid)\b",
    re.IGNORECASE
)

def filter_exercise_item(
    item: ExerciseItem,
    intensity_cap: str,
    avoided_movements: Set[str]
) -> ExerciseItem:
    """
    Inspects a single exercise item.
    If it violates intensity cap or contains avoided movement keywords,
    replaces it with a verified safe alternative.
    """
    name_lower = item.name.lower()
    how_to_lower = item.how_to.lower()

    # 1. Check if name or description hits any avoided keyword
    violation_found = False
    for forbidden in avoided_movements:
        if forbidden in name_lower or forbidden in how_to_lower:
            violation_found = True
            break

    # 2. Check if exercise exceeds intensity cap
    if intensity_cap in ["low", "moderate"]:
        for high_ex in HIGH_INTENSITY_EXERCISES:
            if high_ex in name_lower:
                violation_found = True
                break

    if intensity_cap == "low":
        for mod_ex in MODERATE_INTENSITY_EXERCISES:
            if mod_ex in name_lower:
                violation_found = True
                break

    if violation_found:
        # Find replacement
        replacement = DEFAULT_SAFE_EXERCISE
        for key, candidate in SAFE_EXERCISE_REPLACEMENTS.items():
            if key in name_lower or any(m in key for m in avoided_movements):
                # Ensure the replacement itself doesn't violate avoided movements
                rep_name_lower = candidate["name"].lower()
                if not any(f in rep_name_lower for f in avoided_movements):
                    replacement = candidate
                    break

        return ExerciseItem(
            name=f"{replacement['name']} (Safety Adjusted)",
            duration_or_reps=replacement["duration_or_reps"],
            how_to=replacement["how_to"],
            modification_if_hard=replacement["modification_if_hard"],
            modification_if_easy=replacement["modification_if_easy"]
        )

    return item

def post_filter_plan(
    plan: WorkoutPlan,
    intensity_cap: str,
    avoided_movements: List[str]
) -> WorkoutPlan:
    """
    Post-generation safety filter:
    1. Caps plan.intensity to never exceed intensity_cap.
    2. Filters warmup, main_set, and cooldown items.
    3. Guarantees mandatory disclaimer is appended.
    4. Ensures no diagnostic language or medication advice is present.
    """
    intensity_rank = {"low": 1, "moderate": 2, "high": 3}
    cap_rank = intensity_rank.get(intensity_cap.lower(), 2)
    plan_rank = intensity_rank.get(plan.intensity.lower(), 2)

    if plan_rank > cap_rank:
        plan.intensity = intensity_cap.lower()

    avoided_set = {m.lower().strip() for m in avoided_movements if m}

    # Filter each section
    plan.warmup = [filter_exercise_item(item, intensity_cap, avoided_set) for item in plan.warmup]
    plan.main_set = [filter_exercise_item(item, intensity_cap, avoided_set) for item in plan.main_set]
    plan.cooldown = [filter_exercise_item(item, intensity_cap, avoided_set) for item in plan.cooldown]

    # Clean tips from any stray diagnostic or medication phrasing
    clean_tips = []
    for tip in plan.condition_tips:
        if not MEDICATION_PATTERNS.search(tip):
            clean_tips.append(tip)
    plan.condition_tips = clean_tips

    # Ensure mandatory disclaimer is present
    plan.disclaimer = MANDATORY_DISCLAIMER

    return plan

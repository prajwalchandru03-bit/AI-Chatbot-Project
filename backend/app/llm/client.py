import json
import re
import logging
from typing import Optional, Dict, Any, List
from app.config import settings
from app.schemas.extraction import HealthExtractionResult
from app.schemas.workout import WorkoutPlan, ExerciseItem
from app.schemas.family import FamilyPlanResponse, PerMemberVersion
from app.schemas.reflection import WeeklyStats, NextWeekAdjustments, WeeklyReflectionResponse
from app.llm.prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    PLAN_GENERATION_SYSTEM_PROMPT,
    FAMILY_PLAN_SYSTEM_PROMPT,
    WEEKLY_REFLECTION_SYSTEM_PROMPT
)
from app.core.sanitization import wrap_in_data_tags
from app.safety.rules import check_raw_text_for_red_flags

logger = logging.getLogger(__name__)

LANGUAGE_MAP = {
    "en": "English",
    "hi": "Hindi (हिंदी)",
    "kn": "Kannada (ಕನ್ನಡ)"
}

class LLMClient:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.mock_fallback = settings.LLM_MOCK_FALLBACK
        self.client = None
        if self.api_key:
            try:
                from google import genai
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Google GenAI client: {e}")

    def _clean_json_markdown(self, raw: str) -> str:
        """Strips markdown code fences and cleans JSON string."""
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw = "\n".join(lines).strip()
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            raw = raw[start:end+1]
        return raw

    def extract_conditions(self, user_health_text: str) -> HealthExtractionResult:
        """
        LLM Call #1: Extracts health information and risk status.
        Validates with Pydantic; retries once if invalid.
        """
        has_red_flag, symptom = check_raw_text_for_red_flags(user_health_text)
        
        if self.client:
            prompt = (
                f"{EXTRACTION_SYSTEM_PROMPT}\n\n"
                f"Analyze this user health statement:\n"
                f"{wrap_in_data_tags(user_health_text, 'user_health_description')}"
            )
            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt,
                    )
                    cleaned = self._clean_json_markdown(response.text)
                    data = json.loads(cleaned)
                    result = HealthExtractionResult(**data)
                    if has_red_flag:
                        result.red_flag = True
                    return result
                except Exception as e:
                    logger.warning(f"Extraction attempt {attempt+1} failed: {e}")
                    prompt += f"\n\nPrevious attempt failed with error: {e}. Output VALID JSON ONLY."

        return self._mock_extraction(user_health_text, has_red_flag)

    def _mock_extraction(self, text: str, has_red_flag: bool) -> HealthExtractionResult:
        t = (text or "").lower().strip()
        conditions: List[str] = []
        body_areas: List[str] = []
        severity = "mild"
        medications: List[str] = []
        doctor_restrictions: List[str] = []
        risk_level = "low"
        needs_follow_up = False
        follow_up_question = None

        if has_red_flag:
            risk_level = "high"
            return HealthExtractionResult(
                conditions=["emergency symptom"],
                body_areas=["chest" if "chest" in t else "general"],
                severity="severe",
                risk_level="high",
                red_flag=True,
                needs_follow_up=False
            )

        if not t or t in ["none", "no", "nothing", "healthy", "n/a", "i am fine"]:
            return HealthExtractionResult(
                conditions=[],
                body_areas=[],
                severity="mild",
                risk_level="low",
                red_flag=False,
                needs_follow_up=False
            )

        if "sugar" in t or "diabetes" in t:
            conditions.append("diabetes")
            body_areas.append("metabolic")
            risk_level = "medium"
        if "bp" in t or "blood pressure" in t or "hypertension" in t:
            conditions.append("hypertension")
            body_areas.append("cardiovascular")
            risk_level = "medium"
        if "weak knee" in t or "knee pain" in t or "bad knee" in t or "knees hurt" in t or "knee" in t:
            conditions.append("knee pain")
            body_areas.append("knee")
            doctor_restrictions.append("avoid deep squats and jumping")
        if "back pain" in t or "bad back" in t or "slip disc" in t or "lower back" in t:
            conditions.append("lower back pain")
            body_areas.append("lower back")
            doctor_restrictions.append("avoid heavy spinal loads")
        if "shoulder" in t:
            conditions.append("shoulder pain")
            body_areas.append("shoulder")
            doctor_restrictions.append("avoid heavy overhead pressing")
        if "asthma" in t or "wheezing" in t:
            conditions.append("asthma")
            body_areas.append("respiratory")
            risk_level = "medium"
        if "bypass" in t or "stent" in t or "heart attack" in t or "surgery" in t or "heart problem" in t or "cardiac" in t:
            conditions.append("cardiovascular condition")
            body_areas.append("heart")
            risk_level = "high"
            severity = "severe"
        if "pregnant" in t or "pregnancy" in t:
            conditions.append("pregnancy")
            body_areas.append("pelvic")
            risk_level = "medium"

        if not conditions and len(t) < 30 and any(w in t for w in ["weird", "unwell", "something", "sometimes", "not good"]):
            risk_level = "unknown"
            needs_follow_up = True
            follow_up_question = "Could you tell me a bit more about what you're feeling, such as pain in a joint or shortness of breath?"

        return HealthExtractionResult(
            conditions=conditions,
            body_areas=body_areas,
            severity=severity,
            medications=medications,
            doctor_clearance="no" if risk_level == "high" else "unknown",
            doctor_restrictions=doctor_restrictions,
            risk_level=risk_level,
            red_flag=False,
            needs_follow_up=needs_follow_up,
            follow_up_question=follow_up_question
        )

    def generate_workout_plan(
        self,
        profile_dict: Dict[str, Any],
        extraction: HealthExtractionResult,
        intensity_cap: str,
        avoided_movements: List[str],
        rag_chunks: List[Dict[str, str]],
        context_notes: str = ""
    ) -> WorkoutPlan:
        lang = profile_dict.get("preferred_language", "en")
        language_name = LANGUAGE_MAP.get(lang, "English")

        if self.client:
            user_context = {
                "age": profile_dict.get("age"),
                "equipment": profile_dict.get("equipment"),
                "minutes_available": profile_dict.get("minutes_available"),
                "primary_goal": profile_dict.get("primary_goal"),
                "intensity_cap": intensity_cap,
                "avoided_movements": avoided_movements,
                "conditions": extraction.conditions,
                "body_areas": extraction.body_areas,
                "context_notes": context_notes,
                "clinical_guidelines": [c["title"] + ": " + c["content"] for c in rag_chunks]
            }

            prompt = (
                f"{PLAN_GENERATION_SYSTEM_PROMPT.format(language_name=language_name)}\n\n"
                f"Generate a customized plan for this profile:\n"
                f"{json.dumps(user_context, indent=2)}"
            )

            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt,
                    )
                    cleaned = self._clean_json_markdown(response.text)
                    data = json.loads(cleaned)
                    plan = WorkoutPlan(**data)
                    return plan
                except Exception as e:
                    logger.warning(f"Plan generation attempt {attempt+1} failed: {e}")
                    prompt += f"\n\nPrevious attempt failed with error: {e}. Output VALID JSON matching the schema."

        return self._mock_workout_plan(
            profile_dict=profile_dict,
            extraction=extraction,
            intensity_cap=intensity_cap,
            avoided_movements=avoided_movements,
            lang=lang,
            context_notes=context_notes
        )

    def _mock_workout_plan(
        self,
        profile_dict: Dict[str, Any],
        extraction: HealthExtractionResult,
        intensity_cap: str,
        avoided_movements: List[str],
        lang: str,
        context_notes: str = ""
    ) -> WorkoutPlan:
        age = profile_dict.get("age", 30)
        minutes = min(profile_dict.get("minutes_available", 20), 45)
        goal = profile_dict.get("primary_goal", "stay healthy")
        
        titles = {
            "en": f"FitGuide Daily Routine: {goal.title()}",
            "hi": f"फिटगाइड दैनिक व्यायाम: {goal.title()}",
            "kn": f"ಫಿಟ್‌ಗೈಡ್ ದೈನಂದಿನ ವ್ಯಾಯಾಮ: {goal.title()}"
        }
        title = titles.get(lang, titles["en"])

        if age < 18:
            warmup = [
                ExerciseItem(
                    name="Fun Animal Walks (Bear & Crab)",
                    duration_or_reps="2 minutes",
                    how_to="Crawl on hands and feet in bear crawl, then flip onto hands and feet facing up for crab walk.",
                    modification_if_hard="Take a break every 30 seconds",
                    modification_if_easy="Crawl faster or navigate around obstacles"
                ),
                ExerciseItem(
                    name="Arm Windmills & Star Steps",
                    duration_or_reps="2 minutes",
                    how_to="Swing arms in big circles forward and backward, then step out lightly.",
                    modification_if_hard="Step out one foot at a time",
                    modification_if_easy="Speed up arm circles"
                )
            ]
            main_set = [
                ExerciseItem(
                    name="Superhero Bodyweight Squats",
                    duration_or_reps="8-10 reps (2 sets)",
                    how_to="Stand tall with feet hip-width, reach hands forward like a flying superhero, sit back and stand tall.",
                    modification_if_hard="Sit down to a chair and stand back up",
                    modification_if_easy="Hold the bottom position for 2 seconds"
                ),
                ExerciseItem(
                    name="Playful Balance Walk (Tightrope)",
                    duration_or_reps="3 minutes",
                    how_to="Imagine walking along a straight line on the floor, placing heel to toe with arms outstretched.",
                    modification_if_hard="Keep arms out wide for balance",
                    modification_if_easy="Try closing one eye for 5 seconds"
                ),
                ExerciseItem(
                    name="Wall Push-Up Target Touches",
                    duration_or_reps="8-10 reps",
                    how_to="Stand facing wall, push away smoothly and gently touch shoulder with opposite hand.",
                    modification_if_hard="Stand closer to the wall",
                    modification_if_easy="Step feet further away from the wall"
                )
            ]
            cooldown = [
                ExerciseItem(
                    name="Slow Butterfly Stretch & Breathing",
                    duration_or_reps="2 minutes",
                    how_to="Sit on floor with soles of feet together, gently flutter knees while taking deep breaths.",
                    modification_if_hard="Keep feet further away from hips",
                    modification_if_easy="Gently lean forward with flat back"
                )
            ]
        elif age >= 65 or intensity_cap == "low":
            warmup = [
                ExerciseItem(
                    name="Seated Shoulder Rolls & Deep Breathing",
                    duration_or_reps="2 minutes",
                    how_to="Sit tall in a sturdy chair. Roll shoulders smoothly up, back, and down while inhaling and exhaling deeply.",
                    modification_if_hard="Roll one shoulder at a time",
                    modification_if_easy="Add gentle neck stretches left and right"
                ),
                ExerciseItem(
                    name="Seated Ankle Circles & Calf Pumps",
                    duration_or_reps="2 minutes",
                    how_to="Lift one foot slightly off the floor, circle the ankle 10 times clockwise, then counter-clockwise. Switch sides.",
                    modification_if_hard="Keep heel on floor while circling toes",
                    modification_if_easy="Extend leg straight out for more core activation"
                )
            ]
            main_set = [
                ExerciseItem(
                    name="Sturdy Chair Sit-to-Stand",
                    duration_or_reps="8-10 reps",
                    how_to="From a seated position, cross arms over chest (or use armrests), press through heels to stand, then lower back down slowly.",
                    modification_if_hard="Use hands on knees or chair arms to assist",
                    modification_if_easy="Do not fully sit down; just tap chair and stand"
                ),
                ExerciseItem(
                    name="Single-Leg Balance with Chair Support",
                    duration_or_reps="15-20 seconds each leg",
                    how_to="Stand behind chair holding the backrest. Lift one foot off the floor and balance steadily.",
                    modification_if_hard="Keep both hands on the chair",
                    modification_if_easy="Hold with just fingertips, or hover hands above chair"
                ),
                ExerciseItem(
                    name="Seated Torso Twist & Reach",
                    duration_or_reps="8 reps each side",
                    how_to="Sit tall, gently turn upper body to the right, place left hand on outer right thigh, look over right shoulder.",
                    modification_if_hard="Perform with smaller range of motion",
                    modification_if_easy="Hold the gentle twist for 5 seconds each side"
                )
            ]
            cooldown = [
                ExerciseItem(
                    name="Diaphragmatic Breathing & Gentle Hamstring Stretch",
                    duration_or_reps="3 minutes",
                    how_to="Extend one heel forward on the floor, hinge slightly forward from hips keeping back straight. Take slow, deep belly breaths.",
                    modification_if_hard="Keep hands on hips, do not reach",
                    modification_if_easy="Gently reach toward toes while maintaining neutral spine"
                )
            ]
        else:
            warmup = [
                ExerciseItem(
                    name="Arm Circles & Hip Openers",
                    duration_or_reps="2 minutes",
                    how_to="Stand tall with feet shoulder-width, perform controlled arm circles, then gentle hip rotations.",
                    modification_if_hard="Smaller circles",
                    modification_if_easy="Faster rhythm"
                ),
                ExerciseItem(
                    name="High Knees / Step-in-Place",
                    duration_or_reps="2 minutes",
                    how_to="March briskly in place, bringing knees up toward hip level with active arm pumping.",
                    modification_if_hard="Low marching step without high knee lift",
                    modification_if_easy="Add a light jog tempo"
                )
            ]
            main_set = [
                ExerciseItem(
                    name="Bodyweight Squats or Wall Sits",
                    duration_or_reps="10-12 reps",
                    how_to="Hinge at hips, push knees outward in line with toes, lower to parallel, then drive up through heels.",
                    modification_if_hard="Wall sit or shallow quarter-squat",
                    modification_if_easy="Add a 2-second pause at the bottom"
                ),
                ExerciseItem(
                    name="Incline / Floor Push-Ups",
                    duration_or_reps="8-12 reps",
                    how_to="Hands shoulder-width apart, keep body in a rigid straight line, lower chest towards surface and press up.",
                    modification_if_hard="Perform against a sturdy table, counter, or wall",
                    modification_if_easy="Standard floor push-ups with controlled tempo"
                ),
                ExerciseItem(
                    name="Bird-Dog Stability Holds",
                    duration_or_reps="8 reps each side",
                    how_to="On hands and knees, reach opposite arm forward and opposite leg back without rotating hips.",
                    modification_if_hard="Lift only one arm or one leg at a time",
                    modification_if_easy="Hold top position for 3 seconds"
                )
            ]
            cooldown = [
                ExerciseItem(
                    name="Doorway Chest Opener & Quad Stretch",
                    duration_or_reps="3 minutes",
                    how_to="Place forearm on doorway, step slightly forward to stretch chest, then hold wall and gently stretch front of thigh.",
                    modification_if_hard="Use a towel around ankle for quad stretch",
                    modification_if_easy="Deepen chest rotation gently"
                )
            ]

        tips = [
            "Maintain continuous, relaxed breathing throughout each exercise - never hold your breath.",
            "Stay well hydrated before and after your session."
        ]
        if extraction.conditions:
            tips.append(f"Adapted for your described health context ({', '.join(extraction.conditions)}).")

        stop_if = [
            "Any chest pain, tightness, or pressure",
            "Dizziness, lightheadedness, or feeling faint",
            "Sharp or unusual pain in any joint"
        ]

        return WorkoutPlan(
            title=title,
            total_minutes=minutes,
            intensity=intensity_cap if intensity_cap in ["low", "moderate", "high"] else "moderate",
            warmup=warmup,
            main_set=main_set,
            cooldown=cooldown,
            condition_tips=tips,
            stop_if=stop_if
        )

    # FEATURE A: Family Plan Generator
    def generate_family_plan(
        self,
        participating_members: List[Dict[str, Any]],
        group_intensity_cap: str,
        group_avoided_movements: List[str],
        total_minutes: int,
        lang: str = "en"
    ) -> Dict[str, Any]:
        """
        Generates ONE shared family activity with tailored per-member versions.
        """
        language_name = LANGUAGE_MAP.get(lang, "English")

        if self.client:
            prompt = (
                f"{FAMILY_PLAN_SYSTEM_PROMPT.format(total_minutes=total_minutes, group_intensity_cap=group_intensity_cap, avoided_movements=', '.join(group_avoided_movements), language_name=language_name)}\n\n"
                f"Participating Family Members:\n{json.dumps(participating_members, indent=2)}"
            )
            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    cleaned = self._clean_json_markdown(response.text)
                    data = json.loads(cleaned)
                    return data
                except Exception as e:
                    logger.warning(f"Family plan generation attempt {attempt+1} failed: {e}")

        # Fallback Mock Family Plan
        return self._mock_family_plan(participating_members, group_intensity_cap, group_avoided_movements, total_minutes, lang)

    def _mock_family_plan(
        self,
        members: List[Dict[str, Any]],
        intensity_cap: str,
        avoided: List[str],
        total_minutes: int,
        lang: str
    ) -> Dict[str, Any]:
        title = "Family Adventure Circle & Balloon Rally" if lang == "en" else "पारिवारिक गतिविधि चक्र"
        steps = [
            "Step 1: Family Warm-Up Circle - Everyone stands (or sits) in a circle, rolling shoulders and taking 5 deep synchronised belly breaths together.",
            "Step 2: Follow-the-Leader Movement Game - Take turns being the movement leader for 30 seconds each, demonstrating an arm wave, marching step, or gentle knee lift.",
            "Step 3: The Balloon / Soft Ball Rally - Keep a light balloon or soft ball in the air together while moving around the room or passing seated across the circle.",
            "Step 4: Gentle Victory Stretch & High-Fives - Cool down with side reaches, hamstring stretches, and celebrate completing the workout together!"
        ]

        per_member = []
        for m in members:
            age = m.get("age", 30)
            name = m.get("name", "Member")
            m_id = m.get("id", 0)

            if age < 18:
                role = "Chief Balloon Navigator & Fun Energy Leader"
                easier = "Tap balloon with two hands; march at a normal walking pace"
                harder = "Try balancing on one foot while keeping balloon in play"
                note = "Play-based movement; keep it fun and safe without heavy lifting."
            elif age >= 65 or intensity_cap == "low":
                role = "Stability Anchor & Gentle Movement Guide"
                easier = "Participate fully seated in a sturdy dining chair"
                harder = "Stand with chair backrest within fingertip touch for balance"
                note = "Low-impact balance and joint mobility focus with chair safety."
            else:
                role = "Active Rhythm Builder & Spotter"
                easier = "Perform seated or slow down stepping cadence"
                harder = "Add a soft quarter-squat between balloon passes"
                note = "Steady pacing and encouraging the family."

            per_member.append({
                "member_id": m_id,
                "member_name": name,
                "role_or_version": role,
                "easier_option": easier,
                "harder_option": harder,
                "safety_note": note
            })

        return {
            "title": title,
            "total_minutes": total_minutes,
            "shared_activity_steps": steps,
            "per_member_versions": per_member,
            "fun_challenge": "Can your family keep the balloon in the air for 25 consecutive team taps without it touching the floor?",
            "stop_if": [
                "Any member experiences dizziness, lightheadedness, or sudden breathlessness",
                "Any sharp joint pain or discomfort during movement"
            ],
            "disclaimer": "FitGuide gives general wellness guidance, not medical advice. Consult your doctor, especially if any member has an underlying health condition."
        }

    # FEATURE B: Weekly Reflection Generator
    def generate_weekly_reflection(
        self,
        stats: WeeklyStats,
        user_name: str = "User",
        lang: str = "en"
    ) -> Dict[str, Any]:
        """
        Generates weekly reflection from purely deterministic stats.
        """
        language_name = LANGUAGE_MAP.get(lang, "English")

        if self.client:
            prompt = (
                f"{WEEKLY_REFLECTION_SYSTEM_PROMPT}\n\n"
                f"User: {user_name}\n"
                f"Stats Summary:\n{json.dumps(stats.model_dump(), indent=2)}"
            )
            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    cleaned = self._clean_json_markdown(response.text)
                    data = json.loads(cleaned)
                    return data
                except Exception as e:
                    logger.warning(f"Weekly reflection generation attempt {attempt+1} failed: {e}")

        # Fallback Mock Reflection
        return self._mock_weekly_reflection(stats, user_name, lang)

    def _mock_weekly_reflection(
        self,
        stats: WeeklyStats,
        user_name: str,
        lang: str
    ) -> Dict[str, Any]:
        rate = stats.completion_rate
        pain_trend = stats.pain_trend

        # Empty week
        if stats.workouts_completed == 0:
            return {
                "summary_text": "Every fresh week is a clean slate! Even small steps count. Whenever you are ready, let's start with just a gentle 5-minute movement session.",
                "wins": [
                    "You took the first step by checking your weekly progress",
                    "Ready for a fresh, positive start this coming week"
                ],
                "watch_outs": [
                    "Life gets busy; keeping routines short and barrier-free helps consistency"
                ],
                "next_week_adjustments": {
                    "intensity_change": "same",
                    "suggested_days_per_week": 3,
                    "focus_area": "Gentle Mobility & Easy Walking",
                    "tiny_goal": "Just 5 minutes, 3 days this week"
                },
                "doctor_flag": False
            }

        # Active week
        wins = []
        watch_outs = []
        intensity_change = "same"
        doctor_flag = False

        if stats.current_streak >= 3:
            wins.append(f"Outstanding consistency! Built a {stats.current_streak}-day workout streak.")
        if stats.total_active_minutes >= 60:
            wins.append(f"Logged {stats.total_active_minutes} total active minutes this week, supporting cardiovascular health.")
        if stats.feedback_counts.get("just_right", 0) >= 2:
            wins.append("Found your sweet spot with multiple workouts feeling 'just right'.")
        if not wins:
            wins.append(f"Completed {stats.workouts_completed} workouts toward your healthy lifestyle.")

        if pain_trend == "up":
            watch_outs.append("Pain reports have increased over your recent sessions. We strongly advise pausing strenuous exercises and consulting your physician.")
            intensity_change = "decrease"
            doctor_flag = True
        elif stats.feedback_counts.get("too_hard", 0) >= 2:
            watch_outs.append("You noted several workouts felt 'too hard'. Let's dial down the intensity next week to aid full recovery.")
            intensity_change = "decrease"
        elif rate < 0.5:
            watch_outs.append("You finished fewer than half of your scheduled sessions. Let's make goals smaller and easier to achieve.")
            intensity_change = "same"
        else:
            if stats.feedback_counts.get("too_easy", 0) >= 3 and pain_trend != "up":
                intensity_change = "increase"
                wins.append("Exercises felt consistently easy—ready for a gentle progression!")

        tiny_goal = "Complete 15 minutes of movement, 4 days this week."
        if rate < 0.5:
            tiny_goal = "Just 5 minutes of stretching or walking, 3 days this week."

        summary = f"Great work dedicating time to your body this week! You logged {stats.workouts_completed} sessions totaling {stats.total_active_minutes} minutes."
        if doctor_flag:
            summary += " Please prioritize joint rest and consult your healthcare provider regarding recent discomfort."

        return {
            "summary_text": summary,
            "wins": wins[:3],
            "watch_outs": watch_outs if watch_outs else ["Remember to stay hydrated before and after every workout."],
            "next_week_adjustments": {
                "intensity_change": intensity_change,
                "suggested_days_per_week": max(2, min(5, stats.workouts_completed if rate >= 0.5 else 3)),
                "focus_area": "Mobility & Restorative Recovery" if (doctor_flag or intensity_change == "decrease") else "Progressive Strength & Core",
                "tiny_goal": tiny_goal
            },
            "doctor_flag": doctor_flag
        }

llm_client = LLMClient()

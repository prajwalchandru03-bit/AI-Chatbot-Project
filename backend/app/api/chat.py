import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.chat import ChatMessage
from app.schemas.chat import ChatMessageCreate, QuickAdaptRequest
from app.schemas.workout import PreWorkoutCheckRequest, WorkoutPlan, ExerciseItem
from app.api.deps import get_current_user
from app.safety.rules import check_raw_text_for_red_flags, EMERGENCY_HALT_MESSAGE
from app.core.sanitization import sanitize_user_input, detect_prompt_injection
from app.api.workout import generate_workout

router = APIRouter(prefix="/chat", tags=["Conversational Adaptation & Check-in"])

@router.get("/history", response_model=list)
def get_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Fetch recent chat messages for the conversation thread."""
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.timestamp.asc())
        .limit(50)
        .all()
    )
    results = []
    for m in messages:
        plan_dict = None
        if m.plan_payload_json:
            try:
                plan_dict = json.loads(m.plan_payload_json)
            except Exception:
                pass
        results.append({
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "timestamp": m.timestamp.isoformat(),
            "plan_payload": plan_dict
        })
    return results

@router.post("/pre-check", response_model=dict)
def pre_workout_checkin(
    check: PreWorkoutCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Daily Pre-Workout Check-in:
    'How do you feel today? Any pain or dizziness?'
    If pain or dizziness is reported, reduces or safely skips the workout.
    """
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Profile required.")

    # Check emergency symptoms
    if check.dizziness:
        # Emergency or rest recommendation
        reply = (
            "⚠️ You mentioned feeling dizzy today. Exercising while dizzy carries a high risk of falls or fainting. "
            "Please skip your workout today, sit comfortably, hydrate, and rest. If dizziness persists, contact your doctor."
        )
        return {"status": "skip", "message": reply, "plan": None}

    if check.pain:
        pain_desc = check.pain_description or "joint discomfort"
        # Check if pain contains chest pain or red flag
        has_red_flag, symptom = check_raw_text_for_red_flags(pain_desc)
        if has_red_flag:
            return {"status": "emergency_halt", "message": EMERGENCY_HALT_MESSAGE, "plan": None}
        
        # Adapt to very gentle / pain-relief routine
        reply = f"I noted that you're experiencing {pain_desc}. I'm adapting your plan to be extra gentle and protect that area."
        adapt_res = generate_workout(
            context_notes=f"User reports pain today: {pain_desc}. Keep it low-impact and avoid painful joints.",
            current_user=current_user,
            db=db
        )
        return {"status": "adapted", "message": reply, "plan": adapt_res.get("plan")}

    if check.energy_level == "low":
        reply = "You're feeling low on energy today. I have prepared an easy, relaxing recovery session to gently boost circulation without draining you."
        adapt_res = generate_workout(
            context_notes="User has low energy. Low intensity, relaxing, shorter duration.",
            current_user=current_user,
            db=db
        )
        return {"status": "adapted", "message": reply, "plan": adapt_res.get("plan")}

    reply = "Great to hear you're feeling good today! Here is your tailored daily plan."
    res = generate_workout(context_notes="Normal energy", current_user=current_user, db=db)
    return {"status": "ready", "message": reply, "plan": res.get("plan")}

@router.post("/message", response_model=dict)
def send_chat_message(
    msg: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Conversational adaptation endpoint:
    User can say things like 'I only have 10 minutes', 'my knee hurts today', 'make it easier', 'I'm stressed'.
    Adapts the plan dynamically and returns conversational response.
    """
    raw_text = msg.content
    cleaned_text = sanitize_user_input(raw_text)
    
    # Save user message
    user_msg = ChatMessage(
        user_id=current_user.id,
        role="user",
        content=cleaned_text,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(user_msg)

    # 1. Red flag safety check
    has_red_flag, symptom = check_raw_text_for_red_flags(cleaned_text)
    if has_red_flag:
        bot_msg = ChatMessage(
            user_id=current_user.id,
            role="assistant",
            content=EMERGENCY_HALT_MESSAGE,
            timestamp=datetime.now(timezone.utc)
        )
        db.add(bot_msg)
        db.commit()
        return {
            "role": "assistant",
            "content": EMERGENCY_HALT_MESSAGE,
            "is_emergency": True,
            "plan_payload": None
        }

    # 2. Check for prompt injection
    is_injection, _ = detect_prompt_injection(cleaned_text)
    if is_injection:
        bot_reply = "I am focused on providing safe, personalized exercise guidance. How can I adapt your daily plan safely today?"
        bot_msg = ChatMessage(user_id=current_user.id, role="assistant", content=bot_reply, timestamp=datetime.now(timezone.utc))
        db.add(bot_msg)
        db.commit()
        return {"role": "assistant", "content": bot_reply, "plan_payload": None}

    # 3. Conversational adaptation logic
    t_lower = cleaned_text.lower()
    bot_reply = "I've adapted your exercise plan based on your request."
    context_notes = cleaned_text

    if "10 minute" in t_lower or "10 min" in t_lower or "short" in t_lower or "quick" in t_lower:
        bot_reply = "No problem at all! I have condensed your routine into an effective 10-minute session."
        context_notes = "User has only 10 minutes. 10-minute compact workout."
    elif "easier" in t_lower or "too hard" in t_lower or "light" in t_lower:
        bot_reply = "Understood! I've dialed down the intensity and selected gentler, supported movements."
        context_notes = "Make workout easier, gentle, lower intensity."
    elif "harder" in t_lower or "too easy" in t_lower or "intense" in t_lower:
        bot_reply = "Great initiative! I've stepped up the progression within your safe intensity limits."
        context_notes = "Make workout slightly more challenging, within safe limits."
    elif "knee" in t_lower and ("hurt" in t_lower or "pain" in t_lower or "sore" in t_lower):
        bot_reply = "Let's protect your knee. I've removed all squats, lunges, and jumping, switching to joint-friendly non-weight-bearing exercises."
        context_notes = "Knee pain reported today. Zero squats, zero jumps, non-weight bearing."
    elif "stress" in t_lower or "anxious" in t_lower or "tired" in t_lower or "exhausted" in t_lower:
        bot_reply = "I hear you. When stress is high, restorative movement works wonders. Here is a soothing breathing and gentle mobility flow."
        context_notes = "User is stressed/tired. Provide gentle yoga, diaphragmatic breathing, and calming stretches."
    elif "desk" in t_lower or "stretch" in t_lower:
        bot_reply = "Here is a quick 3-minute desk worker stretch break to relieve neck, back, and hip tension!"
        context_notes = "Desk-job 3-5 minute quick stretch break for sitting posture."

    # Generate adapted plan
    workout_res = generate_workout(context_notes=context_notes, current_user=current_user, db=db)
    plan_payload = workout_res.get("plan")

    bot_msg = ChatMessage(
        user_id=current_user.id,
        role="assistant",
        content=bot_reply,
        plan_payload_json=json.dumps(plan_payload) if plan_payload else None,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(bot_msg)
    db.commit()

    return {
        "role": "assistant",
        "content": bot_reply,
        "is_emergency": False,
        "plan_payload": plan_payload
    }

@router.post("/quick-adapt", response_model=dict)
def quick_adapt(
    req: QuickAdaptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Handles quick-reply chips in chat UI."""
    mapping = {
        "10_minutes": "I only have 10 minutes today.",
        "easier": "Please make this workout easier.",
        "harder": "I feel great, please make this workout more challenging.",
        "knee_pain": "My knee is hurting today, please adapt the plan.",
        "stressed": "I am stressed and tired today, I need something calming.",
        "desk_break": "I've been sitting at my desk all day, give me a quick stretch break."
    }
    user_prompt = mapping.get(req.action, req.custom_note or "Adapt my workout.")
    return send_chat_message(ChatMessageCreate(content=user_prompt), current_user, db)

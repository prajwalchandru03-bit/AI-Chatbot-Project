from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey, Date, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, date, timezone
from app.database import Base

class WorkoutLog(Base):
    __tablename__ = "workout_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    log_date = Column(Date, default=date.today, index=True)
    title = Column(String(255), nullable=False)
    total_minutes = Column(Integer, default=20)
    intensity = Column(String(50), default="moderate")
    plan_json = Column(Text, nullable=False)  # Complete JSON representation of the plan
    completed = Column(Boolean, default=False)
    feedback_rating = Column(String(30), nullable=True) # "too_easy", "just_right", "too_hard"
    user_notes = Column(Text, nullable=True)
    logged_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Feature A: Family Mode support
    source = Column(String(30), default="individual") # "individual" or "family"
    family_member_id = Column(Integer, ForeignKey("family_members.id", ondelete="SET NULL"), nullable=True)
    member_name = Column(String(100), nullable=True)

    # Feature B: Pain & Sensation Tracking for Reflection
    pain_reported = Column(Boolean, default=False)
    pain_notes = Column(Text, nullable=True)

    user = relationship("User", back_populates="workout_logs")
    family_member = relationship("FamilyMember", back_populates="workout_logs")

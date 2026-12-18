from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey, Date, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base

class WeeklyReflection(Base):
    __tablename__ = "weekly_reflections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    week_start_date = Column(Date, nullable=False)
    week_end_date = Column(Date, nullable=False)
    stats_json = Column(Text, nullable=False) # Computed Python stats
    summary_text = Column(Text, nullable=False)
    wins_json = Column(Text, nullable=False) # JSON list
    watch_outs_json = Column(Text, nullable=False) # JSON list
    adjustment_json = Column(Text, nullable=False) # JSON object
    doctor_flag = Column(Boolean, default=False)
    applied = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="weekly_reflections")

from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base
from app.core.encryption import encrypt_field, decrypt_field

class FamilyMember(Base):
    __tablename__ = "family_members"

    id = Column(Integer, primary_key=True, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    sex = Column(String(30), nullable=True)
    activity_level = Column(String(50), default="light")
    
    # Encrypted Sensitive Health Fields
    encrypted_raw_health_text = Column(Text, nullable=True)
    encrypted_health_notes = Column(Text, nullable=True) # JSON of extracted conditions
    
    risk_level = Column(String(20), default="low") # low, medium, high, unknown
    intensity_cap = Column(String(20), default="moderate") # low, moderate, high
    doctor_clearance_confirmed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owner = relationship("User", back_populates="family_members")
    workout_logs = relationship("WorkoutLog", back_populates="family_member")

    @property
    def raw_health_text(self) -> str:
        return decrypt_field(self.encrypted_raw_health_text or "")

    @raw_health_text.setter
    def raw_health_text(self, value: str):
        self.encrypted_raw_health_text = encrypt_field(value or "")

    @property
    def health_notes_json(self) -> str:
        return decrypt_field(self.encrypted_health_notes or "")

    @health_notes_json.setter
    def health_notes_json(self, value: str):
        self.encrypted_health_notes = encrypt_field(value or "")

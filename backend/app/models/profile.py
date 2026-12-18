from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base
from app.core.encryption import encrypt_field, decrypt_field

class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Demographics & Fitness Info
    age = Column(Integer, nullable=False)
    sex = Column(String(30), nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    activity_level = Column(String(50), default="light")  # sedentary, light, moderate, active
    primary_goal = Column(String(50), default="stay healthy") # stay healthy, lose weight, build strength, improve flexibility, reduce stress
    minutes_available = Column(Integer, default=30)
    equipment = Column(String(50), default="none")  # none, home, gym
    
    # Encrypted Sensitive Health Information
    encrypted_raw_health_text = Column(Text, nullable=True)
    encrypted_extracted_conditions = Column(Text, nullable=True)
    
    # Safety & Clinical Status
    current_risk_level = Column(String(20), default="low") # low, medium, high, unknown
    intensity_cap = Column(String(20), default="moderate")  # low, moderate, high
    doctor_clearance_confirmed = Column(Boolean, default=False)
    preferred_language = Column(String(10), default="en") # en, hi, kn
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="profile")

    @property
    def raw_health_text(self) -> str:
        return decrypt_field(self.encrypted_raw_health_text or "")

    @raw_health_text.setter
    def raw_health_text(self, value: str):
        self.encrypted_raw_health_text = encrypt_field(value or "")

    @property
    def extracted_conditions_json(self) -> str:
        return decrypt_field(self.encrypted_extracted_conditions or "")

    @extracted_conditions_json.setter
    def extracted_conditions_json(self, value: str):
        self.encrypted_extracted_conditions = encrypt_field(value or "")

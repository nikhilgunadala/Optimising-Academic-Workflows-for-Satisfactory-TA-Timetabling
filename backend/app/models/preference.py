import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    String, Boolean, DateTime, Integer, ForeignKey,
    UniqueConstraint, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class StudentAvailability(Base):
    __tablename__ = "student_availability"
    __table_args__ = (
        UniqueConstraint("student_id", "time_slot_id", name="uq_student_availability"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    time_slot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("time_slots.id"), nullable=False, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    student_reg_no: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    student_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    slot_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="availability_exceptions")
    time_slot: Mapped["TimeSlot"] = relationship("TimeSlot")


class StudentPreference(Base):
    __tablename__ = "student_preferences"
    __table_args__ = (
        UniqueConstraint("student_id", "preference_rank", name="uq_student_pref_rank"),
        UniqueConstraint("student_id", "subject_id", name="uq_student_pref_subject"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    preference_rank: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 to 5
    student_reg_no: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    student_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    subject_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    subject_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    years_handled: Mapped[Optional[int]] = mapped_column(Integer, default=1, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="preferences")
    subject: Mapped["Subject"] = relationship("Subject")


class StudentLabExperience(Base):
    __tablename__ = "student_lab_experience"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", name="uq_student_lab_experience"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    years_handled: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    student_reg_no: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    student_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    subject_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    subject_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="experience_records")
    subject: Mapped["Subject"] = relationship("Subject")


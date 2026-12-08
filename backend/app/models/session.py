import uuid
from datetime import datetime, timezone
import enum
from typing import List, Optional
from sqlalchemy import (
    String, Boolean, DateTime, Integer, ForeignKey,
    UniqueConstraint, Enum, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class Semester(str, enum.Enum):
    ODD = "ODD"
    EVEN = "EVEN"


class SourceType(str, enum.Enum):
    SYNTHETIC = "SYNTHETIC"
    CSV_IMPORT = "CSV_IMPORT"


class BTechLabSession(Base):
    __tablename__ = "btech_lab_sessions"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "time_slot_id", name="uq_btech_session_room_slot"),
        UniqueConstraint("faculty_id", "time_slot_id", name="uq_btech_session_faculty_slot"),
        UniqueConstraint("section_id", "time_slot_id", name="uq_btech_session_section_slot"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year: Mapped[int] = mapped_column(Integer, nullable=False)  # e.g., 2026
    semester: Mapped[Semester] = mapped_column(Enum(Semester, name="semester_enum"), nullable=False)
    section_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("btech_sections.id"), nullable=False, index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subjects.id"), nullable=False, index=True)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("laboratories.id"), nullable=False, index=True)
    faculty_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("faculties.id"), nullable=False, index=True)
    time_slot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("time_slots.id"), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, name="source_type_enum"), default=SourceType.CSV_IMPORT, nullable=False, index=True)
    subject_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    subject_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    btech_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    laboratory_room: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    faculty_employee_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    faculty_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    slot_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    time_range: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    section: Mapped["BTechSection"] = relationship("BTechSection", back_populates="sessions")
    subject: Mapped["Subject"] = relationship("Subject", back_populates="sessions")
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="sessions")
    faculty: Mapped["Faculty"] = relationship("Faculty", back_populates="supervised_sessions")
    time_slot: Mapped["TimeSlot"] = relationship("TimeSlot", back_populates="sessions")
    assignments: Mapped[List["TimetableAssignment"]] = relationship("TimetableAssignment", back_populates="session", cascade="all, delete-orphan")
    conflicts: Mapped[List["TimetableConflict"]] = relationship("TimetableConflict", back_populates="session", cascade="all, delete-orphan")


class FacultyAvailability(Base):
    __tablename__ = "faculty_availability"
    __table_args__ = (
        UniqueConstraint("faculty_id", "time_slot_id", name="uq_faculty_availability"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faculty_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("faculties.id", ondelete="CASCADE"), nullable=False, index=True)
    time_slot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("time_slots.id"), nullable=False, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationship
    faculty: Mapped["Faculty"] = relationship("Faculty", back_populates="availability_records")
    time_slot: Mapped["TimeSlot"] = relationship("TimeSlot")


class LaboratoryAvailability(Base):
    __tablename__ = "laboratory_availability"
    __table_args__ = (
        UniqueConstraint("laboratory_id", "time_slot_id", name="uq_laboratory_availability"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("laboratories.id", ondelete="CASCADE"), nullable=False, index=True)
    time_slot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("time_slots.id"), nullable=False, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationship
    laboratory: Mapped["Laboratory"] = relationship("Laboratory", back_populates="availability_records")
    time_slot: Mapped["TimeSlot"] = relationship("TimeSlot")


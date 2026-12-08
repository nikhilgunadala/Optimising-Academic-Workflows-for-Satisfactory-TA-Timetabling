import uuid
from datetime import datetime, timezone
import enum
from typing import List, Optional, Any
from sqlalchemy import (
    String, Boolean, DateTime, Integer, Float, ForeignKey,
    UniqueConstraint, Enum, JSON, Text, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class TimetableStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    OPTIMIZED = "OPTIMIZED"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class ConflictCategory(str, enum.Enum):
    A = "A"  # No eligible students exist
    B = "B"  # Eligible students exist, but all are unavailable at session slot
    C = "C"  # Eligible students exist, but all have overlapping assignments (assignment-level conflict)
    D = "D"  # Secondary Hard Constraint: Reserved strictly for future approved hard constraints (never a workload/session cap)
    E = "E"  # Optimization Tradeoff: Reserved for solver-level optimization decisions
    F = "F"  # Invalid session data in base schedule


class TimetableVersion(Base):
    __tablename__ = "timetable_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_tag: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    status: Mapped[TimetableStatus] = mapped_column(Enum(TimetableStatus, name="timetable_status_enum"), default=TimetableStatus.DRAFT, nullable=False, index=True)
    total_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    assigned_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unassigned_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    assignments: Mapped[List["TimetableAssignment"]] = relationship("TimetableAssignment", back_populates="version", cascade="all, delete-orphan")
    conflicts: Mapped[List["TimetableConflict"]] = relationship("TimetableConflict", back_populates="version", cascade="all, delete-orphan")


class TimetableAssignment(Base):
    __tablename__ = "timetable_assignments"
    __table_args__ = (
        UniqueConstraint("version_id", "session_id", name="uq_timetable_version_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("timetable_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("btech_lab_sessions.id"), nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    score_contribution: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    student_reg_no: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    student_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    degree_program: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    subject_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    subject_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    slot_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    time_range: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    laboratory_room: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    faculty_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    section_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    btech_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    version: Mapped["TimetableVersion"] = relationship("TimetableVersion", back_populates="assignments")
    session: Mapped["BTechLabSession"] = relationship("BTechLabSession", back_populates="assignments")
    student: Mapped["Student"] = relationship("Student", back_populates="assignments")


class TimetableConflict(Base):
    __tablename__ = "timetable_conflicts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("timetable_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("btech_lab_sessions.id"), nullable=False, index=True)
    conflict_category: Mapped[ConflictCategory] = mapped_column(Enum(ConflictCategory, name="conflict_category_enum"), nullable=False, index=True)
    diagnostic_message: Mapped[str] = mapped_column(Text, nullable=False)
    evaluated_candidate_details: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    subject_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    subject_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    laboratory_room: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    faculty_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    slot_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    version: Mapped["TimetableVersion"] = relationship("TimetableVersion", back_populates="conflicts")
    session: Mapped["BTechLabSession"] = relationship("BTechLabSession", back_populates="conflicts")


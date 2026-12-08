import uuid
from datetime import datetime, timezone
import enum
from typing import List, Optional
from sqlalchemy import (
    String, Boolean, DateTime, Integer, ForeignKey, Enum, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class DegreeProgram(str, enum.Enum):
    MTECH = "MTECH"
    PHD = "PHD"


class Student(Base):
    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    registration_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    degree_program: Mapped[DegreeProgram] = mapped_column(Enum(DegreeProgram, name="degree_program_enum"), nullable=False, index=True)
    enrollment_year: Mapped[int] = mapped_column(Integer, nullable=False)
    guide_faculty_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("faculties.id"), nullable=True, index=True)
    research_area: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    is_eligible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    department_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    guide_employee_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    guide_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    user_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="student")
    department: Mapped["Department"] = relationship("Department", back_populates="students")
    guide_faculty: Mapped[Optional["Faculty"]] = relationship("Faculty", back_populates="advised_students")
    availability_exceptions: Mapped[List["StudentAvailability"]] = relationship("StudentAvailability", back_populates="student", cascade="all, delete-orphan")
    preferences: Mapped[List["StudentPreference"]] = relationship("StudentPreference", back_populates="student", cascade="all, delete-orphan")
    experience_records: Mapped[List["StudentLabExperience"]] = relationship("StudentLabExperience", back_populates="student", cascade="all, delete-orphan")
    assignments: Mapped[List["TimetableAssignment"]] = relationship("TimetableAssignment", back_populates="student")


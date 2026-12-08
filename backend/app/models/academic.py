import uuid
from datetime import datetime, time, timezone
import enum
from typing import List, Optional
from sqlalchemy import (
    String, Boolean, DateTime, Time, Integer, ForeignKey,
    UniqueConstraint, Enum, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class DayOfWeek(str, enum.Enum):
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    faculties: Mapped[List["Faculty"]] = relationship("Faculty", back_populates="department")
    students: Mapped[List["Student"]] = relationship("Student", back_populates="department")
    subjects: Mapped[List["Subject"]] = relationship("Subject", back_populates="department")
    sections: Mapped[List["BTechSection"]] = relationship("BTechSection", back_populates="department")


class Faculty(Base):
    __tablename__ = "faculties"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    employee_id: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    department_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    research_areas_text: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="faculties")
    research_areas: Mapped[List["FacultyResearchArea"]] = relationship("FacultyResearchArea", back_populates="faculty", cascade="all, delete-orphan")
    advised_students: Mapped[List["Student"]] = relationship("Student", back_populates="guide_faculty")
    supervised_sessions: Mapped[List["BTechLabSession"]] = relationship("BTechLabSession", back_populates="faculty")
    availability_records: Mapped[List["FacultyAvailability"]] = relationship("FacultyAvailability", back_populates="faculty", cascade="all, delete-orphan")


class FacultyResearchArea(Base):
    __tablename__ = "faculty_research_areas"
    __table_args__ = (
        UniqueConstraint("faculty_id", "research_area", name="uq_faculty_research_area"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faculty_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("faculties.id", ondelete="CASCADE"), nullable=False, index=True)
    research_area: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    faculty_employee_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    faculty_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationship
    faculty: Mapped["Faculty"] = relationship("Faculty", back_populates="research_areas")


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    department_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    btech_year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # Canonical curriculum year (1..4)
    is_c_programming: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="subjects")
    sessions: Mapped[List["BTechLabSession"]] = relationship("BTechLabSession", back_populates="subject")


class Laboratory(Base):
    __tablename__ = "laboratories"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    room_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    building: Mapped[str] = mapped_column(String(100), nullable=False)
    workstation_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    is_operational: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    sessions: Mapped[List["BTechLabSession"]] = relationship("BTechLabSession", back_populates="laboratory")
    availability_records: Mapped[List["LaboratoryAvailability"]] = relationship("LaboratoryAvailability", back_populates="laboratory", cascade="all, delete-orphan")


class BTechSection(Base):
    __tablename__ = "btech_sections"
    __table_args__ = (
        UniqueConstraint("academic_year", "department_id", "btech_year", "section_name", name="uq_btech_section"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    academic_year: Mapped[int] = mapped_column(Integer, nullable=False)  # e.g., 2026
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=False, index=True)
    department_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    btech_year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # Standing student cohort year (1..4)
    section_name: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="sections")
    sessions: Mapped[List["BTechLabSession"]] = relationship("BTechLabSession", back_populates="section")


class TimeSlot(Base):
    __tablename__ = "time_slots"
    __table_args__ = (
        UniqueConstraint("day_of_week", "slot_index", name="uq_timeslot_day_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    day_of_week: Mapped[DayOfWeek] = mapped_column(Enum(DayOfWeek, name="day_of_week_enum"), nullable=False, index=True)
    slot_index: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 (09-11), 2 (11-13), 3 (13-15), 4 (15-17)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    # Relationships
    sessions: Mapped[List["BTechLabSession"]] = relationship("BTechLabSession", back_populates="time_slot")


from sqlalchemy import select

from backend.app.core.config import CurricularYearPolicy
from backend.app.models import (
    BTechLabSession, Student, User, UserRole, Department,
    DegreeProgram, SourceType
)
from backend.app.services.synthetic_data_service import SyntheticDataService
from backend.app.services.upstream_validation_service import UpstreamValidationService


def test_seed_and_purge_synthetic_fixtures(db_session):
    """
    Test full lifecycle of synthetic demonstration data:
      1. Seeding creates 206 sessions, 30 M.Tech, 60 Ph.D. students.
      2. Seeded timetable passes upstream validation with 0 collisions.
      3. Purge removes synthetic records cleanly without touching non-synthetic records.
    """
    # 1. Insert a non-synthetic "real" record to ensure purge isolation
    real_dept = Department(code="PROD_DEPT", name="Real Production Department")
    db_session.add(real_dept)
    db_session.flush()

    real_user = User(email="real.admin@university.edu", role=UserRole.ADMIN)
    db_session.add(real_user)
    db_session.commit()

    # 2. Seed synthetic demonstration fixtures
    counts = SyntheticDataService.seed_synthetic_fixtures(db_session)

    assert counts["btech_lab_sessions"] == 206
    assert counts["students"] == 90  # 30 M.Tech + 60 Ph.D.
    assert counts["sections"] == 138  # 44 + 36 + 32 + 26
    assert counts["time_slots"] == 20

    # Verify cohort counts
    mtech_count = db_session.execute(
        select(Student).where(Student.degree_program == DegreeProgram.MTECH)
    ).scalars().all()
    assert len(mtech_count) == 30

    phd_count = db_session.execute(
        select(Student).where(Student.degree_program == DegreeProgram.PHD)
    ).scalars().all()
    assert len(phd_count) == 60

    # 3. Validate upstream schedule of seeded sessions
    val_res = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session,
        policy=CurricularYearPolicy.STRICT
    )
    assert val_res.success is True, f"Seeded synthetic timetable had collisions: {val_res.errors}"
    assert len(val_res.errors) == 0

    # 4. Purge synthetic fixtures
    del_counts = SyntheticDataService.purge_synthetic_data(db_session)

    assert del_counts.get("btech_lab_sessions", 0) == 206
    assert del_counts.get("students", 0) == 90

    # Verify synthetic sessions are gone
    remaining_synth_sess = db_session.execute(
        select(BTechLabSession).where(BTechLabSession.source_type == SourceType.SYNTHETIC)
    ).scalars().all()
    assert len(remaining_synth_sess) == 0

    # Verify synthetic students are gone
    remaining_synth_stud = db_session.execute(
        select(Student).where(
            (Student.registration_number.like("2025MTECHCSE%")) |
            (Student.registration_number.like("2023PHDCSE%"))
        )
    ).scalars().all()
    assert len(remaining_synth_stud) == 0

    # 5. Verify non-synthetic data remains intact (zero data loss on real records)
    persisted_dept = db_session.execute(
        select(Department).where(Department.code == "PROD_DEPT")
    ).scalar_one_or_none()
    assert persisted_dept is not None

    persisted_user = db_session.execute(
        select(User).where(User.email == "real.admin@university.edu")
    ).scalar_one_or_none()
    assert persisted_user is not None


import uuid
from datetime import datetime, timedelta, timezone
from typing import Tuple

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.app.core.config import settings
from backend.app.core.security import (
    hash_password,
    verify_password,
    generate_otp,
    hash_otp,
    verify_otp,
    create_access_token,
)
from backend.app.models.user import User, AdminOtpToken, UserRole
from backend.app.models.student import Student
from backend.app.schemas.auth import TokenResponse
from backend.app.services.audit_service import AuditService


class AuthService:
    """Service handling Admin and Student authentication."""

    @classmethod
    def request_admin_otp(cls, db: Session, email: str) -> Tuple[AdminOtpToken, str]:
        """
        Generates and stores a secure OTP for admin login.
        Returns the token record and the plaintext OTP
        for secure delivery / test harnesses.
        """
        stmt = select(User).where(
            User.email == email.strip().lower(),
            User.role == UserRole.ADMIN,
        )

        admin_user = db.execute(stmt).scalar_one_or_none()

        if not admin_user or not admin_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Admin account with this email was not found or is inactive.",
            )

        # Invalidate any previous unconsumed tokens for this admin
        old_tokens_stmt = select(AdminOtpToken).where(
            AdminOtpToken.user_id == admin_user.id,
            AdminOtpToken.consumed == False,
        )

        for old_t in db.execute(old_tokens_stmt).scalars().all():
            old_t.consumed = True

        plain_otp = generate_otp()
        token_hash = hash_otp(plain_otp)

        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.OTP_EXPIRE_MINUTES
        )

        otp_token = AdminOtpToken(
            id=uuid.uuid4(),
            user_id=admin_user.id,
            otp_hash=token_hash,
            expires_at=expires_at,
            consumed=False,
            attempts_count=0,
            created_at=datetime.now(timezone.utc),
        )

        db.add(otp_token)
        db.commit()
        db.refresh(otp_token)

        AuditService.log(
            db=db,
            actor_id=admin_user.id,
            actor_role="ADMIN",
            action="ADMIN_OTP_REQUESTED",
            entity_name="users",
            entity_id=admin_user.id,
            changes={
                "email": admin_user.email,
                "expires_at": expires_at.isoformat(),
            },
        )

        return otp_token, plain_otp

    @classmethod
    def verify_admin_otp(
        cls,
        db: Session,
        email: str,
        plain_otp: str,
    ) -> TokenResponse:
        """
        Validates OTP, enforces single-use and expiration,
        and issues an authenticated session token.
        """
        stmt = select(User).where(
            User.email == email.strip().lower(),
            User.role == UserRole.ADMIN,
        )

        admin_user = db.execute(stmt).scalar_one_or_none()

        if not admin_user or not admin_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials or inactive admin account.",
            )

        token_stmt = (
            select(AdminOtpToken)
            .where(
                AdminOtpToken.user_id == admin_user.id,
                AdminOtpToken.consumed == False,
            )
            .order_by(AdminOtpToken.created_at.desc())
        )

        otp_token = db.execute(token_stmt).scalars().first()

        if not otp_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "No active unconsumed OTP found for this account. "
                    "Please request a new OTP."
                ),
            )

        # Check expiration
        now = datetime.now(timezone.utc)

        token_exp = otp_token.expires_at

        if token_exp.tzinfo is None:
            token_exp = token_exp.replace(tzinfo=timezone.utc)

        if token_exp < now:
            otp_token.consumed = True
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OTP has expired. Please request a new OTP.",
            )

        # Check attempt limits
        if otp_token.attempts_count >= settings.OTP_MAX_ATTEMPTS:
            otp_token.consumed = True
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Maximum verification attempts exceeded. "
                    "Please request a new OTP."
                ),
            )

        otp_token.attempts_count += 1

        # Constant-time verification
        if not verify_otp(
            plain_otp.strip(),
            otp_token.otp_hash,
        ):
            db.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid OTP provided.",
            )

        # Success - mark consumed immediately
        otp_token.consumed = True
        db.commit()

        # Issue access token
        access_token = create_access_token(
            {
                "sub": str(admin_user.id),
                "email": admin_user.email,
                "role": admin_user.role.value,
            }
        )

        AuditService.log(
            db=db,
            actor_id=admin_user.id,
            actor_role="ADMIN",
            action="ADMIN_LOGIN_SUCCESS",
            entity_name="users",
            entity_id=admin_user.id,
            changes={"email": admin_user.email},
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            role=admin_user.role,
            user_id=admin_user.id,
            email=admin_user.email,
        )

    @classmethod
    def student_register(
        cls,
        db: Session,
        registration_number: str,
        plain_password: str,
    ) -> TokenResponse:
        """
        Registers an existing student using their registration number.

        The student record must already exist in the academic database.
        Registration only creates/sets the login password for that student.
        """
        normalized_registration_number = registration_number.strip().upper()

        stmt = (
            select(Student)
            .options(joinedload(Student.user))
            .where(
                Student.registration_number
                == normalized_registration_number
            )
        )

        student = db.execute(stmt).scalar_one_or_none()

        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student registration number not found.",
            )

        if not student.user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Student account is missing its user record.",
            )

        if not student.user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Student user account is currently inactive.",
            )

        if student.user.password_hash:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Student account is already registered.",
            )

        student.user.password_hash = hash_password(plain_password)

        AuditService.log(
            db=db,
            actor_id=student.user.id,
            actor_role="STUDENT",
            action="STUDENT_REGISTER",
            entity_name="students",
            entity_id=student.id,
            changes={
                "registration_number": student.registration_number,
            },
        )

        db.commit()
        db.refresh(student.user)

        return TokenResponse(
            access_token="",
            token_type="bearer",
            role=student.user.role,
            user_id=student.user.id,
            email=student.user.email,
            student_id=student.id,
            registration_number=student.registration_number,
        )

    @classmethod
    def student_login(
        cls,
        db: Session,
        registration_number: str,
        plain_password: str,
    ) -> TokenResponse:
        """
        Authenticates a student using registration number + password.
        Returns an authenticated session token with student claims.
        """
        stmt = (
            select(Student)
            .options(joinedload(Student.user))
            .where(
                Student.registration_number
                == registration_number.strip().upper()
            )
        )

        student = db.execute(stmt).scalar_one_or_none()

        if not student:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid registration number or password.",
            )

        if not student.user or not student.user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Student user account is currently inactive.",
            )

        if not verify_password(
            plain_password,
            student.user.password_hash,
        ):
            AuditService.log(
                db=db,
                actor_id=student.user.id,
                actor_role="STUDENT",
                action="STUDENT_LOGIN_FAILED",
                entity_name="students",
                entity_id=student.id,
                changes={
                    "registration_number": student.registration_number,
                    "reason": "invalid_password",
                },
            )

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid registration number or password.",
            )

        access_token = create_access_token(
            {
                "sub": str(student.user.id),
                "email": student.user.email,
                "role": student.user.role.value,
                "student_id": str(student.id),
                "registration_number": student.registration_number,
            }
        )

        AuditService.log(
            db=db,
            actor_id=student.user.id,
            actor_role="STUDENT",
            action="STUDENT_LOGIN_SUCCESS",
            entity_name="students",
            entity_id=student.id,
            changes={
                "registration_number": student.registration_number,
            },
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            role=student.user.role,
            user_id=student.user.id,
            email=student.user.email,
            student_id=student.id,
            registration_number=student.registration_number,
        )

    @classmethod
    def admin_register(
        cls,
        db: Session,
        email: str,
        plain_password: str,
    ) -> TokenResponse:
        """
        Registers a new administrator using email + password.
        """
        normalized_email = email.strip().lower()

        stmt = select(User).where(
            User.email == normalized_email
        )

        existing_user = db.execute(stmt).scalar_one_or_none()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        admin_user = User(
            id=uuid.uuid4(),
            email=normalized_email,
            password_hash=hash_password(plain_password),
            role=UserRole.ADMIN,
            is_active=True,
        )

        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)

        AuditService.log(
            db=db,
            actor_id=admin_user.id,
            actor_role="ADMIN",
            action="ADMIN_REGISTER",
            entity_name="users",
            entity_id=admin_user.id,
            changes={
                "email": normalized_email,
            },
        )

        db.commit()

        return TokenResponse(
            access_token="",
            token_type="bearer",
            role=admin_user.role,
            user_id=admin_user.id,
            email=admin_user.email,
        )

    @classmethod
    def admin_login(
        cls,
        db: Session,
        email: str,
        plain_password: str,
    ) -> TokenResponse:
        """
        Authenticates an administrator using email + password.
        Returns an authenticated JWT session token.
        """
        normalized_email = email.strip().lower()

        stmt = select(User).where(
            User.email == normalized_email,
            User.role == UserRole.ADMIN,
        )

        admin_user = db.execute(stmt).scalar_one_or_none()

        if not admin_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not admin_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin account is currently inactive.",
            )

        if not verify_password(
            plain_password,
            admin_user.password_hash,
        ):
            AuditService.log(
                db=db,
                actor_id=admin_user.id,
                actor_role="ADMIN",
                action="ADMIN_LOGIN_FAILED",
                entity_name="users",
                entity_id=admin_user.id,
                changes={
                    "email": admin_user.email,
                    "reason": "invalid_password",
                },
            )

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        access_token = create_access_token(
            {
                "sub": str(admin_user.id),
                "email": admin_user.email,
                "role": admin_user.role.value,
            }
        )

        AuditService.log(
            db=db,
            actor_id=admin_user.id,
            actor_role="ADMIN",
            action="ADMIN_LOGIN_SUCCESS",
            entity_name="users",
            entity_id=admin_user.id,
            changes={
                "email": admin_user.email,
            },
        )

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            role=admin_user.role,
            user_id=admin_user.id,
            email=admin_user.email,
        )
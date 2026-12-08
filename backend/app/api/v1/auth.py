from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.deps import get_sync_db, get_current_user
from backend.app.core.config import settings
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AdminOtpRequest,
    AdminOtpResponse,
    AdminVerifyOtpRequest,
    StudentRegisterRequest,
    AdminRegisterRequest,
    AdminLoginRequest,
    StudentLoginRequest,
    TokenResponse,
    UserProfileResponse,
)
from backend.app.services.auth_service import AuthService


router = APIRouter(
    prefix="/auth",
    tags=["Authentication & Authorization"],
)


@router.post(
    "/admin/request-otp",
    response_model=AdminOtpResponse,
)
def request_admin_otp(
    payload: AdminOtpRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Legacy admin OTP authentication flow.

    Kept for backward compatibility.
    The main Admin Portal now uses email + password.
    """
    token_record, plain_otp = AuthService.request_admin_otp(
        db=db,
        email=payload.email,
    )

    return AdminOtpResponse(
        message=(
            f"OTP successfully generated and dispatched "
            f"to {payload.email}."
        ),
        expires_in_seconds=settings.OTP_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/admin/verify-otp",
    response_model=TokenResponse,
)
def verify_admin_otp(
    payload: AdminVerifyOtpRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Legacy admin OTP verification flow.

    Kept for backward compatibility.
    """
    return AuthService.verify_admin_otp(
        db=db,
        email=payload.email,
        plain_otp=payload.otp,
    )


@router.post(
    "/admin/register",
    response_model=TokenResponse,
)
def admin_register(
    payload: AdminRegisterRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Registers a new admin account using email + password.

    Registration does not authenticate the user.
    The user must subsequently log in using the
    registered email and password.
    """
    return AuthService.admin_register(
        db=db,
        email=payload.email,
        plain_password=payload.password,
    )


@router.post(
    "/admin/login",
    response_model=TokenResponse,
)
def admin_login(
    payload: AdminLoginRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Authenticates an admin using email + password
    and returns a signed JWT access token.
    """
    return AuthService.admin_login(
        db=db,
        email=payload.email,
        plain_password=payload.password,
    )


@router.post(
    "/student/register",
    response_model=TokenResponse,
)
def student_register(
    payload: StudentRegisterRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Registers an existing student using their
    registration number + newly created password.

    Registration does not authenticate the user.
    The student must subsequently log in using
    registration number + password.
    """
    return AuthService.student_register(
        db=db,
        registration_number=payload.registration_number,
        plain_password=payload.password,
    )


@router.post(
    "/student/login",
    response_model=TokenResponse,
)
def student_login(
    payload: StudentLoginRequest,
    db: Session = Depends(get_sync_db),
):
    """
    Authenticates a student using registration number
    + password and returns a signed JWT access token.
    """
    return AuthService.student_login(
        db=db,
        registration_number=payload.registration_number,
        plain_password=payload.password,
    )


@router.get(
    "/me",
    response_model=UserProfileResponse,
)
def get_authenticated_user_profile(
    current_user: User = Depends(get_current_user),
):
    """
    Returns the authenticated principal's profile.
    """
    return current_user
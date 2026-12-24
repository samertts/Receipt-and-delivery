from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str = ""
    token_type: str = "bearer"
    mfa_enrollment_required: bool = False


class RefreshTokenRequest(BaseModel):
    refresh_token: str = ""


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=80, description="اسم المستخدم")
    full_name: str = Field(..., min_length=1, max_length=180, description="الاسم الكامل")
    password: str = Field(..., min_length=8, max_length=128, description="كلمة المرور")
    role: str = Field(
        default="user",
        pattern="^(admin|supervisor|user|auditor)$",
        description="الصلاحية: admin, supervisor, user, auditor",
    )
    organization_id: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=180)
    role: Optional[str] = Field(None, pattern="^(admin|supervisor|user|auditor)$")
    status: Optional[str] = Field(None, pattern="^(active|inactive)$")
    password: Optional[str] = Field(None, min_length=8, max_length=128)
    organization_id: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    username: str
    full_name: str
    role: str
    status: str
    organization_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class MFALoginVerifyRequest(BaseModel):
    challenge_token: str = Field(..., min_length=32, max_length=128)
    code: Optional[str] = Field(None, min_length=6, max_length=6)
    recovery_code: Optional[str] = Field(None, min_length=32, max_length=39)


class MFAEnrollmentStartRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)


class MFAEnrollmentVerifyRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)


class MFARecoveryRotateRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    code: Optional[str] = Field(None, min_length=6, max_length=6)
    recovery_code: Optional[str] = Field(None, min_length=32, max_length=39)


class MFAAdminRecoveryCreateRequest(BaseModel):
    target_user_id: UUID
    current_password: str = Field(..., min_length=1, max_length=128)
    code: Optional[str] = Field(None, min_length=6, max_length=6, pattern="^[0-9]{6}$")
    recovery_code: Optional[str] = Field(None, min_length=32, max_length=39)
    reason: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description="سبب إداري إلزامي؛ يمنع إدخال بيانات المرضى أو تفاصيل سريرية",
    )
    ticket_reference: str = Field(default="", max_length=120, description="Non-PHI incident/ticket reference only.")


class MFAAdminRecoveryDecisionRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    code: Optional[str] = Field(None, min_length=6, max_length=6, pattern="^[0-9]{6}$")
    recovery_code: Optional[str] = Field(None, min_length=32, max_length=39)
    decision_reason: str = Field(default="", max_length=500)


class MFAAdminRecoveryNotificationOutcomeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    code: Optional[str] = Field(None, min_length=6, max_length=6, pattern="^[0-9]{6}$")
    recovery_code: Optional[str] = Field(None, min_length=32, max_length=39)
    outcome: str = Field(..., pattern="^(delivered|failed)$")
    note: str = Field(..., min_length=10, max_length=500, description="Administrative delivery evidence only; do not include patient or clinical information.")

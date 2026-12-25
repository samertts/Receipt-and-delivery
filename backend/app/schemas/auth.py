from datetime import date, datetime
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
    employee_code: str = Field(default="", max_length=80)
    job_title: str = Field(default="", max_length=180)
    grade: str = Field(default="", max_length=40)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=180)
    role: Optional[str] = Field(None, pattern="^(admin|supervisor|user|auditor)$")
    status: Optional[str] = Field(None, pattern="^(active|inactive)$")
    password: Optional[str] = Field(None, min_length=8, max_length=128)
    organization_id: Optional[str] = None
    employee_code: Optional[str] = Field(None, max_length=80)
    job_title: Optional[str] = Field(None, max_length=180)
    grade: Optional[str] = Field(None, max_length=40)
    employment_status: Optional[str] = Field(
        None, pattern="^(active|transferred|seconded|leave|retired|terminated)$"
    )
    administrative_order_number: Optional[str] = Field(None, min_length=1, max_length=100)
    administrative_order_date: Optional[date] = None
    administrative_issuing_authority: Optional[str] = Field(None, min_length=2, max_length=180)
    administrative_effective_date: Optional[date] = None
    administrative_notes: Optional[str] = Field(None, max_length=2000)


class UserResponse(BaseModel):
    id: str
    username: str
    full_name: str
    role: str
    status: str
    organization_id: Optional[str] = None
    employee_code: str = ""
    job_title: str = ""
    grade: str = ""
    employment_status: str = "active"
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

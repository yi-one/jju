"""Pydantic 请求/响应模型。"""
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=4, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=64)


class StudentRegisterRequest(BaseModel):
    username: str = Field(min_length=4, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=64)
    student_no: str = Field(min_length=11, max_length=11, pattern=r"^\d{11}$")
    name: str = Field(min_length=1, max_length=50)
    invite_code: str = Field(min_length=4, max_length=32)
    college: str | None = Field(default=None, max_length=100)
    major: str | None = Field(default=None, max_length=100)
    grade: str | None = Field(default=None, max_length=10)
    phone: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None


class EnterpriseRegisterRequest(BaseModel):
    username: str = Field(min_length=4, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=64)
    name: str = Field(min_length=2, max_length=100)
    credit_code: str | None = Field(default=None, max_length=32)
    intro: str | None = Field(default=None, max_length=2000)
    scale: str | None = Field(default=None, max_length=50)
    industry: str | None = Field(default=None, max_length=50)
    contact_person: str | None = Field(default=None, max_length=50)
    contact_phone: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None


class ProfileUpdateRequest(BaseModel):
    phone: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=6, max_length=64)
    new_password: str = Field(min_length=6, max_length=64)

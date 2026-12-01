"""管理后台（V3）请求模型。"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class AuditRequest(BaseModel):
    action: Literal["approve", "reject"]
    remark: str | None = Field(default=None, max_length=255)


class UserStatusRequest(BaseModel):
    status: Literal["active", "disabled"]


class ResetPasswordRequest(BaseModel):
    new_password: str | None = Field(default=None, min_length=6, max_length=64)


class InvitationCreateRequest(BaseModel):
    batch_no: str = Field(min_length=2, max_length=32)
    count: int = Field(default=5, ge=1, le=50)
    max_uses: int = Field(default=1, ge=1, le=1000)
    expire_date: date


class InvitationStatusRequest(BaseModel):
    status: Literal["active", "disabled"]


class NoticeCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    content: str = Field(min_length=5, max_length=5000)
    status: Literal["published", "offline"] = "published"


class NoticeUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=120)
    content: str | None = Field(default=None, min_length=5, max_length=5000)
    status: Literal["published", "offline"] | None = None


class NoticeStatusRequest(BaseModel):
    status: Literal["published", "offline"]

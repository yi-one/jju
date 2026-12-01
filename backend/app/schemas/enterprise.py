"""企业端（V3）请求模型。"""
from typing import Literal

from pydantic import BaseModel, Field

JOB_TYPE = Literal["internship", "campus", "social"]
APPLICATION_STATUS = Literal["screening", "interviewing", "hired", "rejected"]


class EnterpriseProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    credit_code: str | None = Field(default=None, max_length=32)
    intro: str | None = Field(default=None, max_length=2000)
    scale: str | None = Field(default=None, max_length=50)
    industry: str | None = Field(default=None, max_length=50)
    logo_url: str | None = Field(default=None, max_length=255)
    contact_person: str | None = Field(default=None, max_length=50)
    contact_phone: str | None = Field(default=None, max_length=20)


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    job_type: JOB_TYPE = "campus"
    direction: str = Field(min_length=1, max_length=50)
    city: str = Field(min_length=1, max_length=50)
    salary_min: int = Field(ge=0, le=200000)
    salary_max: int = Field(ge=0, le=200000)
    education: str | None = Field(default=None, max_length=50)
    responsibility: str = Field(min_length=5, max_length=5000)
    requirement: str = Field(min_length=5, max_length=5000)


class JobUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=100)
    job_type: JOB_TYPE | None = None
    direction: str | None = Field(default=None, min_length=1, max_length=50)
    city: str | None = Field(default=None, min_length=1, max_length=50)
    salary_min: int | None = Field(default=None, ge=0, le=200000)
    salary_max: int | None = Field(default=None, ge=0, le=200000)
    education: str | None = Field(default=None, max_length=50)
    responsibility: str | None = Field(default=None, min_length=5, max_length=5000)
    requirement: str | None = Field(default=None, min_length=5, max_length=5000)


class JobStatusRequest(BaseModel):
    status: Literal["on", "off"]


class ApplicationStatusRequest(BaseModel):
    status: APPLICATION_STATUS
    remark: str | None = Field(default=None, max_length=200)

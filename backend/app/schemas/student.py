"""V2 学生档案与投递相关的请求模型。"""
from pydantic import BaseModel, Field


class StudentProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    college: str | None = Field(default=None, max_length=100)
    major: str | None = Field(default=None, max_length=100)
    grade: str | None = Field(default=None, max_length=10)
    intend_city: str | None = Field(default=None, max_length=50)
    intend_direction: str | None = Field(default=None, max_length=50)
    salary_expect_min: int | None = Field(default=None, ge=0, le=200000)
    salary_expect_max: int | None = Field(default=None, ge=0, le=200000)
    self_introduction: str | None = Field(default=None, max_length=2000)


class ApplicationCreateRequest(BaseModel):
    job_id: int = Field(gt=0)
    # V5：可选指定本人已上传的附件简历；不传则使用当前简历
    resume_id: int | None = Field(default=None, gt=0)

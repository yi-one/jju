"""学生档案：在线简历与求职意向（STU-01 / STU-02）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import format_dt, get_student_profile
from app.core.response import ok
from app.core.resume_store import current_resume, resume_payload
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.student import StudentProfileUpdateRequest

router = APIRouter(prefix="/student", tags=["学生档案"])

# 投递前必须完整的字段（V2 使用在线简历，附件简历在 V5 补）
PROFILE_REQUIRED_FIELDS = [
    ("intend_city", "意向城市"),
    ("intend_direction", "意向方向"),
    ("salary_expect_min", "薪资期望下限"),
    ("salary_expect_max", "薪资期望上限"),
    ("self_introduction", "自我评价"),
]


def profile_missing_fields(profile: StudentProfile) -> list[str]:
    missing: list[str] = []
    for field, label in PROFILE_REQUIRED_FIELDS:
        value = getattr(profile, field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(label)
    return missing


def profile_payload(db: Session, profile: StudentProfile) -> dict:
    missing = profile_missing_fields(profile)
    resume = current_resume(db, profile.id)
    return {
        "student_no": profile.student_no,
        "name": profile.name,
        "college": profile.college,
        "major": profile.major,
        "grade": profile.grade,
        "intend_city": profile.intend_city,
        "intend_direction": profile.intend_direction,
        "salary_expect_min": profile.salary_expect_min,
        "salary_expect_max": profile.salary_expect_max,
        "resume_file_path": profile.resume_file_path,
        "resume": (
            resume_payload(resume, "/api/student/resume/download") if resume else None
        ),
        "self_introduction": profile.self_introduction,
        "updated_at": format_dt(profile.updated_at),
        "completeness": {
            "complete": not missing,
            "can_apply": not missing,
            "missing": missing,
        },
    }


def load_profile(db: Session, user: User) -> StudentProfile:
    profile = get_student_profile(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="学生档案不存在，请联系就业办")
    return profile


@router.get("/profile", summary="查看本人简历与求职意向")
def get_profile(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return ok(profile_payload(db, load_profile(db, user)))


@router.put("/profile", summary="保存简历与求职意向")
def update_profile(
    payload: StudentProfileUpdateRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    data = payload.model_dump(exclude_unset=True)

    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="姓名不能为空")
        data["name"] = name

    for field in ("college", "major", "grade", "intend_city", "intend_direction"):
        if field in data:
            value = (data[field] or "").strip()
            data[field] = value or None

    if "self_introduction" in data:
        text = (data["self_introduction"] or "").strip()
        data["self_introduction"] = text or None

    new_min = data.get("salary_expect_min", profile.salary_expect_min)
    new_max = data.get("salary_expect_max", profile.salary_expect_max)
    if new_min is not None and new_max is not None and new_min > new_max:
        raise HTTPException(status_code=400, detail="薪资期望下限不能高于上限")

    for field, value in data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return ok(profile_payload(db, profile), message="简历与求职意向已保存")


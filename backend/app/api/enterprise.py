"""企业端（V3）：企业资料、岗位发布与管理、投递处理（ENT-01 ～ ENT-08）。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import (
    APPLICATION_STATUS_NAME,
    application_brief,
    enterprise_profile_payload,
    format_dt,
    job_manage_item,
)
from app.core.notify import notify_admins, push_message
from app.core.response import ok, ok_page
from app.core.resume_store import application_resume_payload
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.job import Job
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.enterprise import (
    ApplicationStatusRequest,
    EnterpriseProfileUpdateRequest,
    JobCreateRequest,
    JobStatusRequest,
    JobUpdateRequest,
)

router = APIRouter(prefix="/enterprise", tags=["企业端"])

# 投递状态机：待筛选 → 面试中 → 已录用 / 未通过
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "screening": {"interviewing", "rejected"},
    "interviewing": {"hired", "rejected"},
    "hired": set(),
    "rejected": set(),
}


def load_enterprise(db: Session, user: User) -> Enterprise:
    ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
    if ent is None:
        raise HTTPException(status_code=404, detail="企业资料不存在，请联系就业办")
    return ent


def load_own_job(db: Session, ent: Enterprise, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="岗位不存在")
    if job.enterprise_id != ent.id:
        raise HTTPException(status_code=403, detail="无权操作其他企业的岗位")
    return job


def validate_salary(salary_min: int | None, salary_max: int | None) -> None:
    if salary_min is None or salary_max is None:
        raise HTTPException(status_code=400, detail="请填写薪资区间")
    if salary_min > salary_max:
        raise HTTPException(status_code=400, detail="薪资下限不能高于上限")


def job_application_counts(db: Session, job_ids: list[int]) -> dict[int, int]:
    if not job_ids:
        return {}
    rows = db.execute(
        select(Application.job_id, func.count(Application.id))
        .where(Application.job_id.in_(job_ids))
        .group_by(Application.job_id)
    ).all()
    return {job_id: count for job_id, count in rows}


def application_item(
    db: Session,
    application: Application,
    job: Job,
    profile: StudentProfile,
    student_user: User,
) -> dict:
    data = application_brief(application)
    data["resume"] = application_resume_payload(db, application)
    data["job"] = {
        "id": job.id,
        "title": job.title,
        "job_type": job.job_type,
        "direction": job.direction,
        "city": job.city,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "education": job.education,
    }
    data["student"] = {
        "id": profile.id,
        "name": profile.name,
        "student_no": profile.student_no,
        "college": profile.college,
        "major": profile.major,
        "grade": profile.grade,
        "intend_city": profile.intend_city,
        "intend_direction": profile.intend_direction,
        "salary_expect_min": profile.salary_expect_min,
        "salary_expect_max": profile.salary_expect_max,
        "self_introduction": profile.self_introduction,
        "phone": student_user.phone,
        "email": student_user.email,
    }
    return data


def load_application_row(db: Session, ent: Enterprise, application_id: int):
    row = db.execute(
        select(Application, Job, StudentProfile, User)
        .join(Job, Application.job_id == Job.id)
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .where(Application.id == application_id, Job.enterprise_id == ent.id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="投递记录不存在或不属于本企业")
    return row


# ---------------------------------------------------------------------------
# 企业资料
# ---------------------------------------------------------------------------
@router.get("/profile", summary="查看本企业资料与审核状态")
def get_profile(
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    return ok(enterprise_profile_payload(ent, user))


@router.put("/profile", summary="更新企业资料（驳回后保存将重新提交审核）")
def update_profile(
    payload: EnterpriseProfileUpdateRequest,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    data = payload.model_dump(exclude_unset=True)

    for field in ("name", "credit_code", "intro", "scale", "industry", "logo_url",
                  "contact_person", "contact_phone"):
        if field in data:
            value = (data[field] or "").strip()
            data[field] = value or None

    if "name" in data and not data["name"]:
        raise HTTPException(status_code=400, detail="企业名称不能为空")

    for field, value in data.items():
        setattr(ent, field, value)

    resubmitted = False
    if ent.audit_status == "rejected":
        ent.audit_status = "pending"
        ent.audit_remark = None
        ent.audited_by = None
        ent.audited_at = None
        resubmitted = True
        notify_admins(
            db,
            title="企业重新提交资质审核",
            content=f"企业「{ent.name}」已修改资料并重新提交审核，请前往企业审核页处理。",
            related_type="enterprise",
            related_id=ent.id,
        )

    db.commit()
    db.refresh(ent)
    message = "资料已重新提交，等待就业办审核" if resubmitted else "企业资料已保存"
    return ok(enterprise_profile_payload(ent, user), message=message)


# ---------------------------------------------------------------------------
# 岗位管理
# ---------------------------------------------------------------------------
@router.get("/jobs", summary="本企业岗位列表")
def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    keyword: str | None = Query(None, max_length=50),
    audit_status: str | None = Query(None, pattern="^(pending|approved|rejected)$"),
    status: str | None = Query(None, pattern="^(on|off)$"),
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    conditions = [Job.enterprise_id == ent.id]
    if audit_status:
        conditions.append(Job.audit_status == audit_status)
    if status:
        conditions.append(Job.status == status)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(Job.title.like(like), Job.direction.like(like), Job.city.like(like))
        )

    total = db.scalar(select(func.count(Job.id)).where(*conditions)) or 0
    jobs = db.scalars(
        select(Job)
        .where(*conditions)
        .order_by(Job.updated_at.desc(), Job.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    counts = job_application_counts(db, [job.id for job in jobs])
    items = [job_manage_item(job, ent, application_count=counts.get(job.id, 0)) for job in jobs]
    return ok_page(items, page, page_size, total)


@router.get("/jobs/{job_id}", summary="本企业岗位详情")
def get_job(
    job_id: int,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    job = load_own_job(db, ent, job_id)
    counts = job_application_counts(db, [job.id])
    return ok(job_manage_item(job, ent, application_count=counts.get(job.id, 0)))


@router.post("/jobs", summary="发布岗位（提交审核）")
def create_job(
    payload: JobCreateRequest,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    if ent.audit_status != "approved":
        raise HTTPException(status_code=400, detail="企业资料审核通过后才能发布岗位")
    validate_salary(payload.salary_min, payload.salary_max)

    job = Job(
        enterprise_id=ent.id,
        title=payload.title.strip(),
        job_type=payload.job_type,
        direction=payload.direction.strip(),
        city=payload.city.strip(),
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        education=(payload.education or "").strip() or None,
        responsibility=payload.responsibility.strip(),
        requirement=payload.requirement.strip(),
        audit_status="pending",
        status="on",
    )
    db.add(job)
    db.flush()
    notify_admins(
        db,
        title="新的岗位待审核",
        content=f"企业「{ent.name}」提交岗位「{job.title}」，请前往岗位审核页处理。",
        related_type="job",
        related_id=job.id,
    )
    db.commit()
    db.refresh(job)
    return ok(job_manage_item(job, ent, application_count=0), message="岗位已提交审核")


@router.put("/jobs/{job_id}", summary="编辑本企业岗位（修改后重新审核）")
def update_job(
    job_id: int,
    payload: JobUpdateRequest,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    job = load_own_job(db, ent, job_id)
    data = payload.model_dump(exclude_unset=True)

    new_min = data.get("salary_min", job.salary_min)
    new_max = data.get("salary_max", job.salary_max)
    validate_salary(new_min, new_max)

    for field in ("title", "direction", "city", "education", "responsibility", "requirement"):
        if field in data:
            value = (data[field] or "").strip()
            data[field] = value or None
    if "title" in data and not data["title"]:
        raise HTTPException(status_code=400, detail="岗位名称不能为空")

    for field, value in data.items():
        setattr(job, field, value)

    if job.audit_status in ("approved", "rejected"):
        job.audit_status = "pending"
        job.audit_remark = None
        job.audited_by = None
        job.audited_at = None
        notify_admins(
            db,
            title="岗位修改后重新提交审核",
            content=f"企业「{ent.name}」修改岗位「{job.title}」，等待重新审核。",
            related_type="job",
            related_id=job.id,
        )

    db.commit()
    db.refresh(job)
    counts = job_application_counts(db, [job.id])
    return ok(
        job_manage_item(job, ent, application_count=counts.get(job.id, 0)),
        message="岗位已保存并提交审核",
    )


@router.patch("/jobs/{job_id}/status", summary="岗位下架 / 重新上架")
def update_job_status(
    job_id: int,
    payload: JobStatusRequest,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    job = load_own_job(db, ent, job_id)

    if payload.status == "on" and job.audit_status != "approved":
        raise HTTPException(status_code=400, detail="岗位尚未审核通过，不能上架")
    if payload.status == "on" and job.published_at is None:
        job.published_at = datetime.now()
    job.status = payload.status
    db.commit()
    db.refresh(job)
    counts = job_application_counts(db, [job.id])
    message = "岗位已上架" if payload.status == "on" else "岗位已下架"
    return ok(job_manage_item(job, ent, application_count=counts.get(job.id, 0)), message=message)


# ---------------------------------------------------------------------------
# 投递处理
# ---------------------------------------------------------------------------
@router.get("/applications", summary="本企业收到的投递列表")
def list_applications(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = Query(None, pattern="^(screening|interviewing|hired|rejected)$"),
    job_id: int | None = Query(None, ge=1),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    conditions = [Job.enterprise_id == ent.id]
    if status:
        conditions.append(Application.status == status)
    if job_id:
        conditions.append(Application.job_id == job_id)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(
                StudentProfile.name.like(like),
                StudentProfile.student_no.like(like),
                Job.title.like(like),
            )
        )

    total = (
        db.scalar(
            select(func.count(Application.id))
            .join(Job, Application.job_id == Job.id)
            .join(StudentProfile, Application.student_id == StudentProfile.id)
            .where(*conditions)
        )
        or 0
    )

    rows = db.execute(
        select(Application, Job, StudentProfile, User)
        .join(Job, Application.job_id == Job.id)
        .join(StudentProfile, Application.student_id == StudentProfile.id)
        .join(User, StudentProfile.user_id == User.id)
        .where(*conditions)
        .order_by(Application.updated_at.desc(), Application.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [application_item(db, app, job, profile, student) for app, job, profile, student in rows]
    return ok_page(items, page, page_size, total)


@router.get("/applications/{application_id}", summary="本企业投递详情")
def get_application(
    application_id: int,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    app, job, profile, student = load_application_row(db, ent, application_id)
    return ok(application_item(db, app, job, profile, student))


@router.patch("/applications/{application_id}/status", summary="更新投递状态")
def update_application_status(
    application_id: int,
    payload: ApplicationStatusRequest,
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = load_enterprise(db, user)
    app, job, profile, student = load_application_row(db, ent, application_id)

    if payload.status == app.status:
        return ok(application_item(db, app, job, profile, student), message="投递状态未变化")
    if payload.status not in ALLOWED_TRANSITIONS.get(app.status, set()):
        current = APPLICATION_STATUS_NAME.get(app.status, app.status)
        raise HTTPException(
            status_code=400,
            detail=f"当前状态「{current}」不能流转到该状态",
        )

    app.status = payload.status
    status_name = APPLICATION_STATUS_NAME.get(payload.status, payload.status)
    remark = (payload.remark or "").strip()
    content = (
        f"您投递的「{job.title}」（{ent.name}）状态已更新为「{status_name}」。"
    )
    if remark:
        content += f"\n企业备注：{remark}"
    push_message(
        db,
        profile.user_id,
        title=f"投递状态更新：{job.title}",
        content=content,
        msg_type="application",
        related_type="application",
        related_id=app.id,
    )
    db.commit()
    db.refresh(app)
    return ok(
        application_item(db, app, job, profile, student),
        message=f"投递状态已更新为「{status_name}」",
    )


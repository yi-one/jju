"""投递模块：投递岗位、我的投递、投递详情（APP-01 ～ APP-03）。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import (
    application_brief,
    enterprise_brief,
    get_student_profile,
    get_visible_job,
    job_brief,
)
from app.core.response import ok, ok_page
from app.core.resume_store import application_resume_payload
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.job import Job
from app.models.resume import ResumeFile
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.student import ApplicationCreateRequest
from app.api.student import profile_missing_fields

router = APIRouter(prefix="/applications", tags=["投递"])


def load_profile(db: Session, user: User) -> StudentProfile:
    profile = get_student_profile(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="学生档案不存在，请联系就业办")
    return profile


def application_item(db: Session, application: Application, job: Job, ent: Enterprise) -> dict:
    data = application_brief(application)
    brief = job_brief(job, ent, application_status=application.status)
    brief.update(
        {
            "responsibility": job.responsibility,
            "requirement": job.requirement,
        }
    )
    data["job"] = brief
    data["resume"] = application_resume_payload(db, application)
    return data


@router.get("", summary="我的投递列表")
def list_applications(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = Query(None, pattern="^(screening|interviewing|hired|rejected)$"),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)

    conditions = [Application.student_id == profile.id]
    if status:
        conditions.append(Application.status == status)

    total = (
        db.scalar(select(func.count(Application.id)).where(*conditions))
        or 0
    )

    rows = db.execute(
        select(Application, Job, Enterprise)
        .join(Job, Application.job_id == Job.id)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(*conditions)
        .order_by(Application.created_at.desc(), Application.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [application_item(db, app, job, ent) for app, job, ent in rows]
    return ok_page(items, page, page_size, total)


@router.post("", summary="投递岗位（重复投递拦截）")
def create_application(
    payload: ApplicationCreateRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    missing = profile_missing_fields(profile)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"请先完善简历与求职意向：{'、'.join(missing)}",
        )

    row = get_visible_job(db, payload.job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="岗位不存在或已下架")
    job, ent = row

    exists = db.scalar(
        select(Application).where(
            Application.student_id == profile.id,
            Application.job_id == job.id,
        )
    )
    if exists is not None:
        raise HTTPException(status_code=400, detail="您已投递过该岗位，请勿重复投递")

    # 只接受本人名下的简历附件，客户端传路径一律忽略，避免越权引用他人文件。
    resume_path = profile.resume_file_path
    if payload.resume_id:
        resume = db.scalar(
            select(ResumeFile).where(
                ResumeFile.id == payload.resume_id,
                ResumeFile.student_id == profile.id,
            )
        )
        if resume is None:
            raise HTTPException(status_code=400, detail="所选附件简历不存在")
        resume_path = resume.stored_path

    application = Application(
        student_id=profile.id,
        job_id=job.id,
        resume_file_path=resume_path,
        status="screening",
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="您已投递过该岗位，请勿重复投递")

    db.refresh(application)
    return ok(application_item(db, application, job, ent), message="投递成功，请留意投递状态")


@router.get("/{application_id}", summary="投递详情（本人记录）")
def get_application_detail(
    application_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    row = db.execute(
        select(Application, Job, Enterprise)
        .join(Job, Application.job_id == Job.id)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(
            Application.id == application_id,
            Application.student_id == profile.id,
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="投递记录不存在")

    application, job, ent = row
    data = application_item(db, application, job, ent)
    data["enterprise"] = enterprise_brief(ent)
    return ok(data)


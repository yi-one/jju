"""岗位模块：列表筛选、搜索、分页与详情（JOB-01 / JOB-02）。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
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
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.job import Job
from app.models.user import User

router = APIRouter(tags=["岗位"])


@router.get("/jobs", summary="岗位列表（类型 / 方向 / 城市 / 薪资 / 学历筛选 + 关键词搜索）")
def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    job_type: str | None = Query(None, pattern="^(internship|campus|social)$"),
    direction: str | None = Query(None, max_length=50),
    city: str | None = Query(None, max_length=50),
    education: str | None = Query(None, max_length=50),
    salary_min: int | None = Query(None, ge=0, le=200000),
    salary_max: int | None = Query(None, ge=0, le=200000),
    keyword: str | None = Query(None, max_length=50),
    sort: str = Query("latest", pattern="^(latest|salary|hot)$"),
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise HTTPException(status_code=400, detail="薪资区间下限不能高于上限")

    conditions = [Job.audit_status == "approved", Job.status == "on"]
    if job_type:
        conditions.append(Job.job_type == job_type)
    if direction:
        conditions.append(Job.direction == direction)
    if city:
        conditions.append(Job.city == city)
    if education:
        conditions.append(Job.education == education)
    if salary_min is not None:
        # 岗位薪资上限（缺省取下限）不低于筛选下限，视为薪资有交集
        conditions.append(func.coalesce(Job.salary_max, Job.salary_min, 0) >= salary_min)
    if salary_max is not None:
        conditions.append(func.coalesce(Job.salary_min, Job.salary_max, 0) <= salary_max)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(
                Job.title.like(like),
                Job.responsibility.like(like),
                Job.requirement.like(like),
                Job.direction.like(like),
                Enterprise.name.like(like),
            )
        )

    total = (
        db.scalar(
            select(func.count(Job.id))
            .join(Enterprise, Job.enterprise_id == Enterprise.id)
            .where(*conditions)
        )
        or 0
    )

    if sort == "salary":
        order_by = func.coalesce(Job.salary_max, Job.salary_min, 0).desc()
    elif sort == "hot":
        order_by = Job.view_count.desc()
    else:
        order_by = func.coalesce(Job.published_at, Job.created_at).desc()

    rows = db.execute(
        select(Job, Enterprise)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(*conditions)
        .order_by(order_by, Job.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    favorite_ids: set[int] = set()
    application_map: dict[int, str] = {}
    if user.role == "student" and rows:
        profile = get_student_profile(db, user.id)
        if profile is not None:
            job_ids = [job.id for job, _ in rows]
            favorite_ids = set(
                db.scalars(
                    select(Favorite.job_id).where(
                        Favorite.student_id == profile.id,
                        Favorite.job_id.in_(job_ids),
                    )
                ).all()
            )
            application_map = {
                item.job_id: item.status
                for item in db.scalars(
                    select(Application).where(
                        Application.student_id == profile.id,
                        Application.job_id.in_(job_ids),
                    )
                ).all()
            }

    items = [
        job_brief(
            job,
            ent,
            is_favorite=job.id in favorite_ids,
            application_status=application_map.get(job.id),
        )
        for job, ent in rows
    ]
    return ok_page(items, page, page_size, total)


@router.get("/jobs/{job_id}", summary="岗位详情（浏览量累加）")
def get_job_detail(
    job_id: int,
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    row = get_visible_job(db, job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="岗位不存在或已下架")
    job, ent = row

    job.view_count = (job.view_count or 0) + 1
    db.commit()
    db.refresh(job)

    is_favorite = False
    application = None
    if user.role == "student":
        profile = get_student_profile(db, user.id)
        if profile is not None:
            is_favorite = (
                db.scalar(
                    select(Favorite.id).where(
                        Favorite.student_id == profile.id,
                        Favorite.job_id == job.id,
                    )
                )
                is not None
            )
            record = db.scalar(
                select(Application).where(
                    Application.student_id == profile.id,
                    Application.job_id == job.id,
                )
            )
            if record is not None:
                application = application_brief(record)

    data = job_brief(
        job,
        ent,
        is_favorite=is_favorite,
        application_status=application["status"] if application else None,
    )
    data.update(
        {
            "responsibility": job.responsibility,
            "requirement": job.requirement,
            "status": job.status,
            "enterprise": enterprise_brief(ent),
            "application": application,
        }
    )
    return ok(data)

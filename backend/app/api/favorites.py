"""收藏模块：收藏 / 取消收藏 / 收藏列表（FAV-01 ～ FAV-03）。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import (
    format_dt,
    get_student_profile,
    get_visible_job,
    job_brief,
)
from app.core.response import ok, ok_page
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.job import Job
from app.models.student_profile import StudentProfile
from app.models.user import User

router = APIRouter(prefix="/favorites", tags=["收藏"])


def load_profile(db: Session, user: User) -> StudentProfile:
    profile = get_student_profile(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="学生档案不存在，请联系就业办")
    return profile


@router.get("", summary="我的收藏列表")
def list_favorites(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)

    total = (
        db.scalar(
            select(func.count(Favorite.id))
            .join(Job, Favorite.job_id == Job.id)
            .where(
                Favorite.student_id == profile.id,
                Job.audit_status == "approved",
                Job.status == "on",
            )
        )
        or 0
    )

    rows = db.execute(
        select(Favorite, Job, Enterprise)
        .join(Job, Favorite.job_id == Job.id)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(
            Favorite.student_id == profile.id,
            Job.audit_status == "approved",
            Job.status == "on",
        )
        .order_by(Favorite.created_at.desc(), Favorite.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        {
            **job_brief(job, ent, is_favorite=True),
            "favorite_id": favorite.id,
            "favorited_at": format_dt(favorite.created_at),
        }
        for favorite, job, ent in rows
    ]
    return ok_page(items, page, page_size, total)


@router.post("/{job_id}", summary="收藏岗位")
def add_favorite(
    job_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    row = get_visible_job(db, job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="岗位不存在或已下架")
    job, _ = row

    exists = db.scalar(
        select(Favorite).where(
            Favorite.student_id == profile.id,
            Favorite.job_id == job.id,
        )
    )
    if exists is not None:
        return ok({"job_id": job.id, "favorited": True}, message="已收藏该岗位")

    favorite = Favorite(student_id=profile.id, job_id=job.id)
    db.add(favorite)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return ok({"job_id": job.id, "favorited": True}, message="已收藏该岗位")

    return ok({"job_id": job.id, "favorited": True}, message="收藏成功")


@router.delete("/{job_id}", summary="取消收藏")
def remove_favorite(
    job_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = load_profile(db, user)
    favorite = db.scalar(
        select(Favorite).where(
            Favorite.student_id == profile.id,
            Favorite.job_id == job_id,
        )
    )
    if favorite is not None:
        db.delete(favorite)
        db.commit()
    return ok({"job_id": job_id, "favorited": False}, message="已取消收藏")

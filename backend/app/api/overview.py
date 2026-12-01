"""各角色首页概览接口：真实统计（V3）。"""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.invitation_code import InvitationCode
from app.models.job import Job
from app.models.message import Message
from app.models.notice import Notice
from app.models.student_profile import StudentProfile
from app.models.user import User

router = APIRouter(tags=["概览"])


def count_of(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


@router.get("/student/overview", summary="学生首页概览")
def student_overview(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    job_count = count_of(db, Job, Job.audit_status == "approved", Job.status == "on")
    favorite_count = 0
    application_count = 0
    interviewing_count = 0
    if profile is not None:
        favorite_count = count_of(db, Favorite, Favorite.student_id == profile.id)
        application_count = count_of(db, Application, Application.student_id == profile.id)
        interviewing_count = count_of(
            db,
            Application,
            Application.student_id == profile.id,
            Application.status == "interviewing",
        )
    return ok(
        {
            "student_no": profile.student_no if profile else None,
            "name": profile.name if profile else None,
            "college": profile.college if profile else None,
            "major": profile.major if profile else None,
            "job_count": job_count,
            "favorite_count": favorite_count,
            "application_count": application_count,
            "interviewing_count": interviewing_count,
            "unread_count": count_of(db, Message, Message.user_id == user.id, Message.is_read.is_(False)),
            "hint": "V3 已开放企业处理投递，状态变化会通过站内消息通知",
        }
    )


@router.get("/enterprise/overview", summary="企业首页概览")
def enterprise_overview(
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
    if ent is None:
        return ok(
            {
                "enterprise_name": None,
                "audit_status": "pending",
                "audit_remark": None,
                "job_count": 0,
                "active_job_count": 0,
                "pending_job_count": 0,
                "application_count": 0,
                "screening_count": 0,
                "unread_count": count_of(db, Message, Message.user_id == user.id, Message.is_read.is_(False)),
                "hint": "企业资料不存在，请联系就业办",
            }
        )

    job_conditions = [Job.enterprise_id == ent.id]
    job_count = count_of(db, Job, *job_conditions)
    active_job_count = count_of(
        db, Job, *job_conditions, Job.audit_status == "approved", Job.status == "on"
    )
    pending_job_count = count_of(db, Job, *job_conditions, Job.audit_status == "pending")

    app_base = (
        select(func.count(Application.id))
        .join(Job, Application.job_id == Job.id)
        .where(Job.enterprise_id == ent.id)
    )
    application_count = db.scalar(app_base) or 0
    screening_count = db.scalar(app_base.where(Application.status == "screening")) or 0

    return ok(
        {
            "enterprise_name": ent.name,
            "audit_status": ent.audit_status,
            "audit_status_name": {
                "pending": "待审核",
                "approved": "已通过",
                "rejected": "已驳回",
            }.get(ent.audit_status, ent.audit_status),
            "audit_remark": ent.audit_remark,
            "job_count": job_count,
            "active_job_count": active_job_count,
            "pending_job_count": pending_job_count,
            "application_count": application_count,
            "screening_count": screening_count,
            "unread_count": count_of(db, Message, Message.user_id == user.id, Message.is_read.is_(False)),
            "hint": "V3 已开放岗位发布、审核状态查看与投递处理",
        }
    )


@router.get("/admin/overview", summary="管理员首页概览")
def admin_overview(
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return ok(
        {
            "user_total": count_of(db, User),
            "student_total": count_of(db, User, User.role == "student"),
            "enterprise_total": count_of(db, User, User.role == "enterprise"),
            "disabled_total": count_of(db, User, User.status == "disabled"),
            "pending_enterprise_total": count_of(db, Enterprise, Enterprise.audit_status == "pending"),
            "pending_job_total": count_of(db, Job, Job.audit_status == "pending"),
            "job_total": count_of(db, Job),
            "online_job_total": count_of(db, Job, Job.audit_status == "approved", Job.status == "on"),
            "application_total": count_of(db, Application),
            "invitation_total": count_of(db, InvitationCode),
            "notice_total": count_of(db, Notice),
            "unread_count": count_of(db, Message, Message.user_id == user.id, Message.is_read.is_(False)),
            "hint": "V3 已开放企业 / 岗位审核、用户与邀请码管理、公告发布",
        }
    )

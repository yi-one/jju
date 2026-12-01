"""岗位展示与业务归属的共用工具：枚举中文名、薪资文本、岗位摘要。"""
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.job import Job
from app.models.student_profile import StudentProfile

JOB_TYPE_NAME = {"internship": "实习", "campus": "校招", "social": "社招"}
APPLICATION_STATUS_NAME = {
    "screening": "待筛选",
    "interviewing": "面试中",
    "hired": "已录用",
    "rejected": "未通过",
}
JOB_AUDIT_STATUS_NAME = {"pending": "待审核", "approved": "已通过", "rejected": "已驳回"}
JOB_STATUS_NAME = {"on": "已上架", "off": "已下架"}
ENTERPRISE_AUDIT_STATUS_NAME = {"pending": "待审核", "approved": "已通过", "rejected": "已驳回"}


def format_dt(value: datetime | None) -> str | None:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else None


def salary_text(salary_min: int | None, salary_max: int | None) -> str:
    """把 3000 / 6000 这类月薪转成 3K-6K 的展示文本。"""
    if not salary_min and not salary_max:
        return "面议"

    def fmt(value: int) -> str:
        return f"{value / 1000:g}K" if value >= 1000 else f"{value}元"

    if salary_min and salary_max:
        return fmt(salary_min) if salary_min == salary_max else f"{fmt(salary_min)}-{fmt(salary_max)}"
    return fmt(salary_min or salary_max or 0)


def get_student_profile(db: Session, user_id: int) -> StudentProfile | None:
    return db.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))


def get_visible_job(db: Session, job_id: int) -> tuple[Job, Enterprise] | None:
    """学生可见岗位：审核通过且上架。"""
    row = db.execute(
        select(Job, Enterprise)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(
            Job.id == job_id,
            Job.audit_status == "approved",
            Job.status == "on",
        )
    ).first()
    if row is None:
        return None
    return row[0], row[1]


def job_brief(
    job: Job,
    ent: Enterprise | None,
    *,
    is_favorite: bool = False,
    application_status: str | None = None,
) -> dict[str, Any]:
    return {
        "id": job.id,
        "title": job.title,
        "job_type": job.job_type,
        "job_type_name": JOB_TYPE_NAME.get(job.job_type, job.job_type),
        "direction": job.direction,
        "city": job.city,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_text": salary_text(job.salary_min, job.salary_max),
        "education": job.education,
        "enterprise_id": job.enterprise_id,
        "enterprise_name": ent.name if ent else None,
        "published_at": format_dt(job.published_at or job.created_at),
        "view_count": job.view_count,
        "is_favorite": is_favorite,
        "application_status": application_status,
        "application_status_name": (
            APPLICATION_STATUS_NAME.get(application_status) if application_status else None
        ),
    }


def enterprise_brief(ent: Enterprise | None) -> dict[str, Any]:
    if ent is None:
        return {}
    return {
        "id": ent.id,
        "name": ent.name,
        "intro": ent.intro,
        "scale": ent.scale,
        "industry": ent.industry,
        "logo_url": ent.logo_url,
        "audit_status": ent.audit_status,
    }


def application_brief(application: Application) -> dict[str, Any]:
    return {
        "id": application.id,
        "status": application.status,
        "status_name": APPLICATION_STATUS_NAME.get(application.status, application.status),
        "resume_file_path": application.resume_file_path,
        "created_at": format_dt(application.created_at),
        "updated_at": format_dt(application.updated_at),
    }


def job_manage_item(
    job: Job,
    ent: Enterprise | None = None,
    *,
    application_count: int | None = None,
) -> dict[str, Any]:
    """企业端 / 管理端岗位条目：含审核、上下架与投递数。"""
    return {
        "id": job.id,
        "title": job.title,
        "job_type": job.job_type,
        "job_type_name": JOB_TYPE_NAME.get(job.job_type, job.job_type),
        "direction": job.direction,
        "city": job.city,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_text": salary_text(job.salary_min, job.salary_max),
        "education": job.education,
        "responsibility": job.responsibility,
        "requirement": job.requirement,
        "enterprise_id": job.enterprise_id,
        "enterprise_name": ent.name if ent else None,
        "audit_status": job.audit_status,
        "audit_status_name": JOB_AUDIT_STATUS_NAME.get(job.audit_status, job.audit_status),
        "audit_remark": job.audit_remark,
        "audited_at": format_dt(job.audited_at),
        "status": job.status,
        "status_name": JOB_STATUS_NAME.get(job.status, job.status),
        "view_count": job.view_count,
        "application_count": application_count,
        "published_at": format_dt(job.published_at),
        "created_at": format_dt(job.created_at),
        "updated_at": format_dt(job.updated_at),
    }


def enterprise_profile_payload(ent: Enterprise, user) -> dict[str, Any]:
    return {
        "id": ent.id,
        "name": ent.name,
        "credit_code": ent.credit_code,
        "intro": ent.intro,
        "scale": ent.scale,
        "industry": ent.industry,
        "logo_url": ent.logo_url,
        "contact_person": ent.contact_person,
        "contact_phone": ent.contact_phone,
        "audit_status": ent.audit_status,
        "audit_status_name": ENTERPRISE_AUDIT_STATUS_NAME.get(
            ent.audit_status, ent.audit_status
        ),
        "audit_remark": ent.audit_remark,
        "audited_at": format_dt(ent.audited_at),
        "created_at": format_dt(ent.created_at),
        "updated_at": format_dt(ent.updated_at),
        "account": {
            "username": user.username,
            "phone": user.phone,
            "email": user.email,
            "status": user.status,
        },
    }

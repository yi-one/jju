"""附件简历的共用工具：存储路径解析、展示字段、投递附件查询。"""
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.job_view import format_dt
from app.models.application import Application
from app.models.resume import ResumeFile


def human_size(size: int | None) -> str:
    size = size or 0
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / 1024 / 1024:.1f} MB"


def resolve_stored_path(stored_path: str | None) -> Path | None:
    """把数据库里的相对路径还原成绝对路径，并确保不越出简历目录。"""
    if not stored_path:
        return None
    root = settings.backend_root.resolve()
    target = (root / stored_path).resolve()
    resume_root = settings.resume_dir.resolve()
    if not target.is_relative_to(resume_root):
        return None
    return target


def resume_payload(resume: ResumeFile, download_url: str | None = None) -> dict:
    return {
        "id": resume.id,
        "file_name": resume.original_name,
        "file_size": resume.file_size,
        "file_size_text": human_size(resume.file_size),
        "content_type": resume.content_type,
        "uploaded_at": format_dt(resume.created_at),
        "download_url": download_url,
    }


def current_resume(db: Session, student_id: int) -> ResumeFile | None:
    return db.scalar(
        select(ResumeFile)
        .where(ResumeFile.student_id == student_id, ResumeFile.is_current.is_(True))
        .order_by(ResumeFile.id.desc())
    )


def resume_for_application(db: Session, application: Application) -> ResumeFile | None:
    if not application.resume_file_path:
        return None
    # 优先按存储路径精确匹配，兼容旧数据只有路径没有记录的情况。
    resume = db.scalar(
        select(ResumeFile)
        .where(
            ResumeFile.student_id == application.student_id,
            ResumeFile.stored_path == application.resume_file_path,
        )
        .order_by(ResumeFile.id.desc())
    )
    return resume


def application_resume_payload(db: Session, application: Application) -> dict | None:
    resume = resume_for_application(db, application)
    if resume is not None:
        return resume_payload(
            resume, f"/api/resume/application/{application.id}/download"
        )
    if application.resume_file_path:
        path = resolve_stored_path(application.resume_file_path)
        name = Path(application.resume_file_path).name
        if path is not None and path.is_file():
            return {
                "id": None,
                "file_name": name,
                "file_size": path.stat().st_size,
                "file_size_text": human_size(path.stat().st_size),
                "content_type": None,
                "uploaded_at": None,
                "download_url": f"/api/resume/application/{application.id}/download",
            }
    return None

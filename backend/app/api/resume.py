"""附件简历：上传、查看、移除与受控下载（V5）。

安全约束：
1. 只接受 PDF / Word，扩展名、Content-Type 与文件头三重校验；
2. 单文件不超过配置上限（默认 5MB），边读边计数，超限立即终止；
3. 文件落盘到 backend/data/resumes/<学生档案 id>/，文件名用 UUID，不使用用户原始文件名；
4. 下载按角色 + 数据归属校验：学生本人、投递岗位所属企业、管理员。
"""
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.job_view import get_student_profile
from app.core.response import ok
from app.core.resume_store import (
    current_resume,
    resume_payload,
    resolve_stored_path,
)
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.job import Job
from app.models.resume import ResumeFile
from app.models.student_profile import StudentProfile
from app.models.user import User

router = APIRouter(tags=["附件简历"])

CHUNK_SIZE = 1024 * 1024


def _load_profile(db: Session, user: User) -> StudentProfile:
    profile = get_student_profile(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="学生档案不存在，请联系就业办")
    return profile


def _clean_filename(name: str | None) -> str:
    raw = Path(name or "").name.strip().replace("\x00", "")
    if not raw:
        raise HTTPException(status_code=400, detail="请选择要上传的简历文件")
    if len(raw) > 120:
        stem, suffix = Path(raw).stem[:100], Path(raw).suffix
        raw = f"{stem}{suffix}"
    return raw


def _check_magic(path: Path, ext: str) -> bool:
    """文件头校验，防止改扩展名绕过。"""
    try:
        with path.open("rb") as fp:
            head = fp.read(8)
    except OSError:
        return False
    if ext == ".pdf":
        return head.startswith(b"%PDF")
    if ext == ".docx":
        return head.startswith(b"PK")
    if ext == ".doc":
        return head.startswith(b"\xd0\xcf\x11\xe0")
    return False


async def _save_upload(file: UploadFile, dest: Path, max_bytes: int) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    try:
        with dest.open("wb") as fp:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(
                        status_code=400,
                        detail=f"简历文件不能超过 {settings.RESUME_MAX_MB}MB",
                    )
                fp.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    finally:
        await file.close()
    if total == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="上传的简历文件为空")
    return total


def _download(original_name: str, stored_path: str | None):
    path = resolve_stored_path(stored_path)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="简历附件不存在，请重新上传")
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=original_name,
    )


# ---------------------------------------------------------------------------
# 学生本人简历
# ---------------------------------------------------------------------------
@router.post("/student/resume", summary="上传 / 替换附件简历")
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = _load_profile(db, user)
    original_name = _clean_filename(file.filename)
    ext = Path(original_name).suffix.lower()
    if ext not in settings.resume_allowed_ext:
        raise HTTPException(status_code=400, detail="简历仅支持 PDF、DOC、DOCX 格式")

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in settings.resume_allowed_content_types:
        raise HTTPException(status_code=400, detail="简历文件类型不合法")

    max_bytes = max(settings.RESUME_MAX_MB, 1) * 1024 * 1024
    stored_name = f"{uuid4().hex}{ext}"
    dest = settings.resume_dir / str(profile.id) / stored_name
    size = await _save_upload(file, dest, max_bytes)

    if not _check_magic(dest, ext):
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="简历文件内容与格式不符，请重新导出后上传")

    stored_path = dest.relative_to(settings.backend_root.resolve()).as_posix()

    db.execute(
        update(ResumeFile)
        .where(ResumeFile.student_id == profile.id, ResumeFile.is_current.is_(True))
        .values(is_current=False)
    )
    resume = ResumeFile(
        student_id=profile.id,
        original_name=original_name,
        stored_path=stored_path,
        content_type=content_type or None,
        file_size=size,
        is_current=True,
    )
    db.add(resume)
    profile.resume_file_path = stored_path
    db.commit()
    db.refresh(resume)
    return ok(
        resume_payload(resume, "/api/student/resume/download"),
        message="简历上传成功，投递时将使用该附件",
    )


@router.get("/student/resume", summary="查看当前附件简历")
def get_resume(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = _load_profile(db, user)
    resume = current_resume(db, profile.id)
    if resume is None:
        return ok(None)
    return ok(resume_payload(resume, "/api/student/resume/download"))


@router.delete("/student/resume", summary="移除当前附件简历（历史投递附件保留）")
def delete_resume(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = _load_profile(db, user)
    resume = current_resume(db, profile.id)
    if resume is None:
        raise HTTPException(status_code=404, detail="当前没有附件简历")
    resume.is_current = False
    profile.resume_file_path = None
    db.commit()
    return ok(message="已移除当前附件简历，历史投递的附件仍保留")


@router.get("/student/resume/download", summary="下载本人附件简历")
def download_own_resume(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = _load_profile(db, user)
    resume = current_resume(db, profile.id)
    stored_path = resume.stored_path if resume else profile.resume_file_path
    name = resume.original_name if resume else Path(stored_path or "").name
    return _download(name, stored_path)


# ---------------------------------------------------------------------------
# 投递附件：学生本人 / 岗位所属企业 / 管理员
# ---------------------------------------------------------------------------
@router.get("/resume/application/{application_id}/download", summary="下载投递附件简历")
def download_application_resume(
    application_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.id == application_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="投递记录不存在")
    application, job = row

    if user.role == "student":
        profile = get_student_profile(db, user.id)
        if profile is None or application.student_id != profile.id:
            raise HTTPException(status_code=403, detail="无权下载该投递的简历")
    elif user.role == "enterprise":
        ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
        if ent is None or job.enterprise_id != ent.id:
            raise HTTPException(status_code=403, detail="无权下载该投递的简历")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="当前角色无权下载简历")

    if not application.resume_file_path:
        raise HTTPException(status_code=404, detail="该投递未附简历附件")

    resume = db.scalar(
        select(ResumeFile).where(
            ResumeFile.student_id == application.student_id,
            ResumeFile.stored_path == application.resume_file_path,
        )
    )
    name = resume.original_name if resume else Path(application.resume_file_path).name
    return _download(name, application.resume_file_path)

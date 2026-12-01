"""管理后台（V3）：企业 / 岗位审核、用户、邀请码、公告（ADM-01 ～ ADM-14）。"""
from datetime import datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import (
    enterprise_profile_payload,
    format_dt,
    job_manage_item,
)
from app.core.notify import push_message
from app.core.response import ok, ok_page
from app.core.security import hash_password
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.invitation_code import InvitationCode
from app.models.invitation_use import InvitationUse
from app.models.job import Job
from app.models.notice import Notice
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.admin import (
    AuditRequest,
    InvitationCreateRequest,
    InvitationStatusRequest,
    NoticeCreateRequest,
    NoticeStatusRequest,
    NoticeUpdateRequest,
    ResetPasswordRequest,
    UserStatusRequest,
)

router = APIRouter(prefix="/admin", tags=["管理后台"])

ROLE_NAME = {"student": "学生", "enterprise": "企业", "admin": "管理员"}
USER_STATUS_NAME = {"active": "正常", "disabled": "已禁用"}
INVITATION_STATUS_NAME = {"active": "可用", "disabled": "已停用"}
NOTICE_STATUS_NAME = {"published": "已发布", "offline": "已下架"}


def enterprise_job_counts(db: Session, enterprise_ids: list[int]) -> tuple[dict, dict]:
    if not enterprise_ids:
        return {}, {}
    job_rows = db.execute(
        select(Job.enterprise_id, func.count(Job.id))
        .where(Job.enterprise_id.in_(enterprise_ids))
        .group_by(Job.enterprise_id)
    ).all()
    app_rows = db.execute(
        select(Job.enterprise_id, func.count(Application.id))
        .join(Application, Application.job_id == Job.id)
        .where(Job.enterprise_id.in_(enterprise_ids))
        .group_by(Job.enterprise_id)
    ).all()
    return (
        {ent_id: count for ent_id, count in job_rows},
        {ent_id: count for ent_id, count in app_rows},
    )


def job_application_counts(db: Session, job_ids: list[int]) -> dict[int, int]:
    if not job_ids:
        return {}
    rows = db.execute(
        select(Application.job_id, func.count(Application.id))
        .where(Application.job_id.in_(job_ids))
        .group_by(Application.job_id)
    ).all()
    return {job_id: count for job_id, count in rows}


def notice_item(notice: Notice, publisher: User | None) -> dict:
    return {
        "id": notice.id,
        "title": notice.title,
        "content": notice.content,
        "status": notice.status,
        "status_name": NOTICE_STATUS_NAME.get(notice.status, notice.status),
        "publisher_name": publisher.username if publisher else "就业办",
        "published_at": format_dt(notice.published_at),
        "created_at": format_dt(notice.created_at),
        "updated_at": format_dt(notice.updated_at),
    }


# ---------------------------------------------------------------------------
# 企业审核
# ---------------------------------------------------------------------------
@router.get("/enterprises", summary="企业列表与审核状态")
def list_enterprises(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    audit_status: str | None = Query(None, pattern="^(pending|approved|rejected)$"),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    conditions = []
    if audit_status:
        conditions.append(Enterprise.audit_status == audit_status)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(
                Enterprise.name.like(like),
                Enterprise.credit_code.like(like),
                Enterprise.contact_person.like(like),
                Enterprise.contact_phone.like(like),
                User.username.like(like),
            )
        )

    total = (
        db.scalar(
            select(func.count(Enterprise.id))
            .join(User, Enterprise.user_id == User.id)
            .where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(Enterprise, User)
        .join(User, Enterprise.user_id == User.id)
        .where(*conditions)
        .order_by(Enterprise.created_at.desc(), Enterprise.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    ent_ids = [ent.id for ent, _ in rows]
    job_counts, app_counts = enterprise_job_counts(db, ent_ids)

    items = []
    for ent, owner in rows:
        data = enterprise_profile_payload(ent, owner)
        data["job_count"] = job_counts.get(ent.id, 0)
        data["application_count"] = app_counts.get(ent.id, 0)
        items.append(data)
    return ok_page(items, page, page_size, total)


@router.patch("/enterprises/{enterprise_id}/audit", summary="审核企业：通过 / 驳回")
def audit_enterprise(
    enterprise_id: int,
    payload: AuditRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    ent = db.get(Enterprise, enterprise_id)
    if ent is None:
        raise HTTPException(status_code=404, detail="企业不存在")

    remark = (payload.remark or "").strip()
    if payload.action == "reject" and not remark:
        raise HTTPException(status_code=400, detail="驳回时必须填写原因")

    ent.audit_status = "approved" if payload.action == "approve" else "rejected"
    ent.audit_remark = remark or ("审核通过" if payload.action == "approve" else None)
    ent.audited_by = user.id
    ent.audited_at = datetime.now()

    if payload.action == "approve":
        push_message(
            db,
            ent.user_id,
            title="企业资质审核通过",
            content=f"您提交的企业资料「{ent.name}」已通过就业办审核，现在可以发布岗位。",
            msg_type="audit",
            related_type="enterprise",
            related_id=ent.id,
        )
    else:
        push_message(
            db,
            ent.user_id,
            title="企业资质审核未通过",
            content=f"很遗憾，企业资料「{ent.name}」未通过审核。驳回原因：{remark}。请修改资料后重新提交。",
            msg_type="audit",
            related_type="enterprise",
            related_id=ent.id,
        )

    db.commit()
    db.refresh(ent)
    owner = db.get(User, ent.user_id)
    return ok(
        enterprise_profile_payload(ent, owner),
        message="企业审核已通过" if payload.action == "approve" else "企业审核已驳回",
    )


# ---------------------------------------------------------------------------
# 岗位审核
# ---------------------------------------------------------------------------
@router.get("/jobs", summary="岗位审核列表")
def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    audit_status: str | None = Query(None, pattern="^(pending|approved|rejected)$"),
    status: str | None = Query(None, pattern="^(on|off)$"),
    enterprise_id: int | None = Query(None, ge=1),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    conditions = []
    if audit_status:
        conditions.append(Job.audit_status == audit_status)
    if status:
        conditions.append(Job.status == status)
    if enterprise_id:
        conditions.append(Job.enterprise_id == enterprise_id)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(
                Job.title.like(like),
                Job.direction.like(like),
                Job.city.like(like),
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
    rows = db.execute(
        select(Job, Enterprise)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(*conditions)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    counts = job_application_counts(db, [job.id for job, _ in rows])
    items = [
        job_manage_item(job, ent, application_count=counts.get(job.id, 0))
        for job, ent in rows
    ]
    return ok_page(items, page, page_size, total)


@router.patch("/jobs/{job_id}/audit", summary="审核岗位：通过 / 驳回")
def audit_job(
    job_id: int,
    payload: AuditRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="岗位不存在")
    ent = db.get(Enterprise, job.enterprise_id)

    remark = (payload.remark or "").strip()
    if payload.action == "reject" and not remark:
        raise HTTPException(status_code=400, detail="驳回时必须填写原因")

    job.audit_status = "approved" if payload.action == "approve" else "rejected"
    job.audit_remark = remark or ("审核通过" if payload.action == "approve" else None)
    job.audited_by = user.id
    job.audited_at = datetime.now()
    if payload.action == "approve" and job.published_at is None:
        job.published_at = datetime.now()

    if ent is not None:
        if payload.action == "approve":
            push_message(
                db,
                ent.user_id,
                title="岗位审核通过",
                content=f"您发布的岗位「{job.title}」已通过审核，学生端现在可以浏览到该岗位。",
                msg_type="audit",
                related_type="job",
                related_id=job.id,
            )
        else:
            push_message(
                db,
                ent.user_id,
                title="岗位审核未通过",
                content=f"您发布的岗位「{job.title}」未通过审核。驳回原因：{remark}。请修改后重新提交。",
                msg_type="audit",
                related_type="job",
                related_id=job.id,
            )

    db.commit()
    db.refresh(job)
    counts = job_application_counts(db, [job.id])
    return ok(
        job_manage_item(job, ent, application_count=counts.get(job.id, 0)),
        message="岗位审核已通过" if payload.action == "approve" else "岗位审核已驳回",
    )


# ---------------------------------------------------------------------------
# 用户管理
# ---------------------------------------------------------------------------
@router.get("/users", summary="用户列表")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    role: str | None = Query(None, pattern="^(student|enterprise|admin)$"),
    status: str | None = Query(None, pattern="^(active|disabled)$"),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    conditions = []
    if role:
        conditions.append(User.role == role)
    if status:
        conditions.append(User.status == status)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(
            or_(
                User.username.like(like),
                User.phone.like(like),
                User.email.like(like),
                StudentProfile.name.like(like),
                StudentProfile.student_no.like(like),
                Enterprise.name.like(like),
            )
        )

    base = (
        select(User, StudentProfile, Enterprise)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .outerjoin(Enterprise, Enterprise.user_id == User.id)
    )
    total = (
        db.scalar(
            select(func.count(User.id))
            .select_from(User)
            .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
            .outerjoin(Enterprise, Enterprise.user_id == User.id)
            .where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        base.where(*conditions)
        .order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = []
    for account, profile, ent in rows:
        items.append(
            {
                "id": account.id,
                "username": account.username,
                "role": account.role,
                "role_name": ROLE_NAME.get(account.role, account.role),
                "status": account.status,
                "status_name": USER_STATUS_NAME.get(account.status, account.status),
                "phone": account.phone,
                "email": account.email,
                "created_at": format_dt(account.created_at),
                "display_name": (
                    profile.name if profile else (ent.name if ent else account.username)
                ),
                "student_no": profile.student_no if profile else None,
                "college": profile.college if profile else None,
                "major": profile.major if profile else None,
                "enterprise_name": ent.name if ent else None,
                "enterprise_audit_status": ent.audit_status if ent else None,
            }
        )
    return ok_page(items, page, page_size, total)


@router.patch("/users/{user_id}/status", summary="禁用 / 启用用户")
def update_user_status(
    user_id: int,
    payload: UserStatusRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="管理员账号不支持禁用 / 启用操作")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="不能操作当前登录账号")

    target.status = payload.status
    if payload.status == "active":
        push_message(
            db,
            target.id,
            title="账号已启用",
            content="您的账号已由就业办恢复启用，可以正常登录使用平台。",
            msg_type="system",
        )
    db.commit()
    return ok(
        {"id": target.id, "status": target.status, "status_name": USER_STATUS_NAME[target.status]},
        message="账号已启用" if payload.status == "active" else "账号已禁用",
    )


@router.post("/users/{user_id}/reset-password", summary="重置用户密码")
def reset_user_password(
    user_id: int,
    payload: ResetPasswordRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="管理员账号请在个人中心修改密码")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="请在个人中心修改自己的密码")

    temp_password = payload.new_password or "123456"
    target.password_hash = hash_password(temp_password)
    db.commit()
    return ok(
        {"username": target.username, "temp_password": temp_password},
        message="密码已重置，请通知用户尽快修改",
    )


# ---------------------------------------------------------------------------
# 邀请码管理
# ---------------------------------------------------------------------------
def invitation_item(code: InvitationCode, creator: User | None) -> dict:
    return {
        "id": code.id,
        "code": code.code,
        "batch_no": code.batch_no,
        "expire_at": format_dt(code.expire_at),
        "max_uses": code.max_uses,
        "used_count": code.used_count,
        "remaining": max(code.max_uses - code.used_count, 0),
        "status": code.status,
        "status_name": INVITATION_STATUS_NAME.get(code.status, code.status),
        "created_by_name": creator.username if creator else None,
        "created_at": format_dt(code.created_at),
    }


@router.get("/invitation-codes", summary="邀请码列表")
def list_invitation_codes(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = Query(None, pattern="^(active|disabled)$"),
    batch_no: str | None = Query(None, max_length=32),
    keyword: str | None = Query(None, max_length=32),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    conditions = []
    if status:
        conditions.append(InvitationCode.status == status)
    if batch_no:
        conditions.append(InvitationCode.batch_no == batch_no)
    if keyword and keyword.strip():
        conditions.append(InvitationCode.code.like(f"%{keyword.strip()}%"))

    total = db.scalar(select(func.count(InvitationCode.id)).where(*conditions)) or 0
    rows = db.execute(
        select(InvitationCode, User)
        .outerjoin(User, InvitationCode.created_by == User.id)
        .where(*conditions)
        .order_by(InvitationCode.created_at.desc(), InvitationCode.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ok_page(
        [invitation_item(code, creator) for code, creator in rows],
        page,
        page_size,
        total,
    )


@router.post("/invitation-codes", summary="批量生成邀请码")
def create_invitation_codes(
    payload: InvitationCreateRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    prefix = f"JJU{datetime.now().year}"
    existing = db.scalars(
        select(InvitationCode.code).where(InvitationCode.code.like(f"{prefix}%"))
    ).all()
    seqs = []
    for code in existing:
        suffix = code[len(prefix):]
        if suffix.isdigit():
            seqs.append(int(suffix))
    next_seq = max(seqs, default=0) + 1

    expire_at = datetime.combine(payload.expire_date, time(23, 59, 59))
    created: list[InvitationCode] = []
    batch_no = payload.batch_no.strip()
    for offset in range(payload.count):
        code = InvitationCode(
            code=f"{prefix}{next_seq + offset:03d}",
            batch_no=batch_no,
            expire_at=expire_at,
            max_uses=payload.max_uses,
            used_count=0,
            status="active",
            created_by=user.id,
        )
        db.add(code)
        created.append(code)
    db.commit()
    for code in created:
        db.refresh(code)
    return ok(
        {
            "batch_no": batch_no,
            "count": len(created),
            "expire_at": format_dt(expire_at),
            "max_uses": payload.max_uses,
            "codes": [c.code for c in created],
        },
        message=f"已生成 {len(created)} 个邀请码",
    )


@router.patch("/invitation-codes/{code_id}/status", summary="停用 / 启用邀请码")
def update_invitation_status(
    code_id: int,
    payload: InvitationStatusRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = db.get(InvitationCode, code_id)
    if code is None:
        raise HTTPException(status_code=404, detail="邀请码不存在")
    code.status = payload.status
    db.commit()
    creator = db.get(User, code.created_by) if code.created_by else None
    return ok(
        invitation_item(code, creator),
        message="邀请码已启用" if payload.status == "active" else "邀请码已停用",
    )


@router.get("/invitation-codes/{code_id}/uses", summary="邀请码使用记录")
def list_invitation_uses(
    code_id: int,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    code = db.get(InvitationCode, code_id)
    if code is None:
        raise HTTPException(status_code=404, detail="邀请码不存在")

    rows = db.execute(
        select(InvitationUse, User, StudentProfile)
        .join(User, InvitationUse.user_id == User.id)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .where(InvitationUse.code_id == code_id)
        .order_by(InvitationUse.created_at.desc(), InvitationUse.id.desc())
    ).all()
    items = [
        {
            "id": use.id,
            "username": account.username,
            "name": profile.name if profile else account.username,
            "student_no": profile.student_no if profile else None,
            "major": profile.major if profile else None,
            "used_at": format_dt(use.created_at),
        }
        for use, account, profile in rows
    ]
    return ok(
        {
            "code": code.code,
            "batch_no": code.batch_no,
            "max_uses": code.max_uses,
            "used_count": code.used_count,
            "list": items,
        }
    )


# ---------------------------------------------------------------------------
# 公告管理
# ---------------------------------------------------------------------------
@router.get("/notices", summary="公告管理列表")
def list_notices(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = Query(None, pattern="^(published|offline)$"),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    conditions = []
    if status:
        conditions.append(Notice.status == status)
    if keyword and keyword.strip():
        like = f"%{keyword.strip()}%"
        conditions.append(or_(Notice.title.like(like), Notice.content.like(like)))

    total = db.scalar(select(func.count(Notice.id)).where(*conditions)) or 0
    rows = db.execute(
        select(Notice, User)
        .outerjoin(User, Notice.publisher_id == User.id)
        .where(*conditions)
        .order_by(func.coalesce(Notice.published_at, Notice.created_at).desc(), Notice.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ok_page(
        [notice_item(notice, publisher) for notice, publisher in rows],
        page,
        page_size,
        total,
    )


@router.post("/notices", summary="发布公告")
def create_notice(
    payload: NoticeCreateRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    notice = Notice(
        title=payload.title.strip(),
        content=payload.content.strip(),
        publisher_id=user.id,
        status=payload.status,
        published_at=datetime.now() if payload.status == "published" else None,
    )
    db.add(notice)
    db.commit()
    db.refresh(notice)
    return ok(notice_item(notice, user), message="公告已保存")


@router.put("/notices/{notice_id}", summary="编辑公告")
def update_notice(
    notice_id: int,
    payload: NoticeUpdateRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    notice = db.get(Notice, notice_id)
    if notice is None:
        raise HTTPException(status_code=404, detail="公告不存在")

    data = payload.model_dump(exclude_unset=True)
    for field in ("title", "content"):
        if field in data and data[field] is not None:
            data[field] = data[field].strip()
    if "status" in data:
        if data["status"] == "published" and notice.published_at is None:
            notice.published_at = datetime.now()
        notice.status = data["status"]
    for field in ("title", "content"):
        if field in data:
            setattr(notice, field, data[field])

    db.commit()
    db.refresh(notice)
    publisher = db.get(User, notice.publisher_id) if notice.publisher_id else user
    return ok(notice_item(notice, publisher), message="公告已更新")


@router.patch("/notices/{notice_id}/status", summary="公告上架 / 下架")
def update_notice_status(
    notice_id: int,
    payload: NoticeStatusRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    notice = db.get(Notice, notice_id)
    if notice is None:
        raise HTTPException(status_code=404, detail="公告不存在")
    notice.status = payload.status
    if payload.status == "published" and notice.published_at is None:
        notice.published_at = datetime.now()
    db.commit()
    db.refresh(notice)
    publisher = db.get(User, notice.publisher_id) if notice.publisher_id else user
    return ok(
        notice_item(notice, publisher),
        message="公告已发布" if payload.status == "published" else "公告已下架",
    )

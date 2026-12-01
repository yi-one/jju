"""认证模块：学生注册、企业注册、登录、退出、当前用户信息、改密码。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.database import get_db
from app.core.response import ok
from app.core.security import (
    create_access_token,
    hash_password,
    token_remaining_seconds,
    verify_password,
)
from app.core import token_store
from app.models.enterprise import Enterprise
from app.models.invitation_code import InvitationCode
from app.models.invitation_use import InvitationUse
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    EnterpriseRegisterRequest,
    LoginRequest,
    ProfileUpdateRequest,
    StudentRegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["认证"])

HOME_PATH = {
    "student": "/student/home",
    "enterprise": "/enterprise/home",
    "admin": "/admin/home",
}

ROLE_NAME = {"student": "学生", "enterprise": "企业", "admin": "管理员"}


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def build_user_payload(user: User, db: Session) -> dict:
    data = {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "role_name": ROLE_NAME.get(user.role, user.role),
        "status": user.status,
        "phone": user.phone,
        "email": user.email,
        "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S") if user.created_at else None,
        "home_path": HOME_PATH.get(user.role, "/"),
        "profile": {},
    }
    if user.role == "student":
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if profile:
            data["profile"] = {
                "student_no": profile.student_no,
                "name": profile.name,
                "college": profile.college,
                "major": profile.major,
                "grade": profile.grade,
            }
    elif user.role == "enterprise":
        ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
        if ent:
            data["profile"] = {
                "enterprise_name": ent.name,
                "audit_status": ent.audit_status,
                "audit_remark": ent.audit_remark,
            }
    return data


def ensure_username_free(db: Session, username: str) -> None:
    if db.scalar(select(User).where(User.username == username)):
        raise HTTPException(status_code=400, detail="该登录账号已被占用，请换一个")


def validate_invitation(db: Session, code: str) -> InvitationCode:
    now = datetime.now()
    invite = db.scalar(select(InvitationCode).where(InvitationCode.code == code.strip().upper()))
    if invite is None:
        raise HTTPException(status_code=400, detail="邀请码不存在，请核对后重试")
    if invite.status != "active":
        raise HTTPException(status_code=400, detail="该邀请码已停用")
    if invite.expire_at < now:
        raise HTTPException(status_code=400, detail="该邀请码已过期")
    if invite.used_count >= invite.max_uses:
        raise HTTPException(status_code=400, detail="该邀请码使用次数已用完")
    return invite


def validate_student_no(db: Session, student_no: str) -> None:
    year = int(student_no[:4])
    current_year = datetime.now().year
    if year < settings.STUDENT_NO_MIN_YEAR or year > current_year + 1:
        raise HTTPException(
            status_code=400,
            detail=f"学号前 4 位应为入学年份（{settings.STUDENT_NO_MIN_YEAR}～{current_year + 1}）",
        )
    if db.scalar(select(StudentProfile).where(StudentProfile.student_no == student_no)):
        raise HTTPException(status_code=400, detail="该学号已注册，请勿重复注册")


# ---------------------------------------------------------------------------
# 注册
# ---------------------------------------------------------------------------
@router.post("/register/student", summary="学生注册（学号 + 邀请码）")
def register_student(payload: StudentRegisterRequest, db: Session = Depends(get_db)):
    ensure_username_free(db, payload.username)
    validate_student_no(db, payload.student_no)
    invite = validate_invitation(db, payload.invite_code)

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="student",
        phone=payload.phone,
        email=payload.email,
        status="active",
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="该登录账号已被占用，请换一个")

    profile = StudentProfile(
        user_id=user.id,
        student_no=payload.student_no,
        name=payload.name,
        college=payload.college or settings.DEFAULT_COLLEGE,
        major=payload.major,
        grade=payload.grade or payload.student_no[:4],
    )
    db.add(profile)
    invite.used_count += 1
    db.add(InvitationUse(code_id=invite.id, user_id=user.id))
    db.commit()
    db.refresh(user)

    return ok(
        {
            "user": build_user_payload(user, db),
            "invite_remaining": invite.max_uses - invite.used_count,
        },
        message="注册成功，请使用登录账号登录",
    )


@router.post("/register/enterprise", summary="企业注册（提交后进入待审核队列）")
def register_enterprise(payload: EnterpriseRegisterRequest, db: Session = Depends(get_db)):
    ensure_username_free(db, payload.username)

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="enterprise",
        phone=payload.phone,
        email=payload.email,
        status="active",
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="该登录账号已被占用，请换一个")

    ent = Enterprise(
        user_id=user.id,
        name=payload.name,
        credit_code=payload.credit_code,
        intro=payload.intro,
        scale=payload.scale,
        industry=payload.industry,
        contact_person=payload.contact_person,
        contact_phone=payload.contact_phone,
        audit_status="pending",
    )
    db.add(ent)
    db.commit()
    db.refresh(user)

    return ok(
        {
            "user": build_user_payload(user, db),
            "audit_status": "pending",
        },
        message="企业资料已提交，等待就业办审核，审核通过后可发布岗位",
    )


# ---------------------------------------------------------------------------
# 登录 / 退出
# ---------------------------------------------------------------------------
@router.post("/login", summary="账号密码登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=400, detail="账号或密码错误")
    if user.status != "active":
        raise HTTPException(status_code=403, detail="账号已被禁用，请联系就业办")

    token, expires_in = create_access_token(
        user_id=user.id, username=user.username, role=user.role
    )
    return ok(
        {
            "token": token,
            "token_type": "Bearer",
            "expires_in": expires_in,
            "user": build_user_payload(user, db),
        },
        message="登录成功",
    )


@router.post("/logout", summary="退出登录")
def logout(
    request: Request,
    user: User = Depends(get_current_user),
):
    auth_header = request.headers.get("authorization", "")
    token = auth_header.replace("Bearer ", "", 1).strip()
    token_store.revoke(token, token_remaining_seconds(token))
    return ok(message="已退出登录")


@router.get("/profile", summary="当前登录用户信息")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ok(build_user_payload(user, db))


@router.put("/profile", summary="更新联系方式")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.email is not None:
        user.email = payload.email
    db.commit()
    db.refresh(user)
    return ok(build_user_payload(user, db), message="资料已更新")


@router.post("/change-password", summary="修改密码")
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码不正确")
    if payload.old_password == payload.new_password:
        raise HTTPException(status_code=400, detail="新密码不能与原密码相同")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return ok(message="密码已修改，请重新登录")

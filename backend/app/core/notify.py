"""站内消息写入工具：业务动作统一从这里发消息。"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.message import Message
from app.models.user import User

MESSAGE_TYPE_NAME = {
    "audit": "审核通知",
    "application": "投递通知",
    "system": "系统消息",
}


def push_message(
    db: Session,
    user_id: int,
    *,
    title: str,
    content: str,
    msg_type: str = "system",
    related_type: str | None = None,
    related_id: int | None = None,
) -> Message:
    """写一条站内消息（不提交事务，由调用方统一 commit）。"""
    message = Message(
        user_id=user_id,
        type=msg_type,
        title=title[:120],
        content=content,
        related_type=related_type,
        related_id=related_id,
    )
    db.add(message)
    return message


def notify_admins(
    db: Session,
    *,
    title: str,
    content: str,
    related_type: str | None = None,
    related_id: int | None = None,
) -> None:
    """给全部启用中的管理员发消息（不提交事务）。"""
    admin_ids = db.scalars(
        select(User.id).where(User.role == "admin", User.status == "active")
    ).all()
    for admin_id in admin_ids:
        push_message(
            db,
            admin_id,
            title=title,
            content=content,
            msg_type="audit",
            related_type=related_type,
            related_id=related_id,
        )

"""站内消息接口（MSG-01 ～ MSG-03）。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.job_view import format_dt
from app.core.notify import MESSAGE_TYPE_NAME
from app.core.response import ok, ok_page
from app.models.message import Message
from app.models.user import User

router = APIRouter(prefix="/messages", tags=["消息"])


def message_item(message: Message) -> dict:
    return {
        "id": message.id,
        "type": message.type,
        "type_name": MESSAGE_TYPE_NAME.get(message.type, message.type),
        "title": message.title,
        "content": message.content,
        "is_read": message.is_read,
        "read_at": format_dt(message.read_at),
        "related_type": message.related_type,
        "related_id": message.related_id,
        "created_at": format_dt(message.created_at),
    }


def unread_total(db: Session, user_id: int) -> int:
    return (
        db.scalar(
            select(func.count(Message.id)).where(
                Message.user_id == user_id, Message.is_read.is_(False)
            )
        )
        or 0
    )


@router.get("", summary="我的消息列表")
def list_messages(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    unread_only: bool = Query(False),
    type: str | None = Query(None, pattern="^(audit|application|system)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conditions = [Message.user_id == user.id]
    if unread_only:
        conditions.append(Message.is_read.is_(False))
    if type:
        conditions.append(Message.type == type)

    total = db.scalar(select(func.count(Message.id)).where(*conditions)) or 0
    rows = db.scalars(
        select(Message)
        .where(*conditions)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ok(
        {
            "page": page,
            "page_size": page_size,
            "total": total,
            "list": [message_item(m) for m in rows],
            "unread_count": unread_total(db, user.id),
        }
    )


@router.get("/unread-count", summary="未读消息数")
def get_unread_count(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ok({"count": unread_total(db, user.id)})


@router.put("/read-all", summary="全部标记已读")
def read_all(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    messages = db.scalars(
        select(Message).where(Message.user_id == user.id, Message.is_read.is_(False))
    ).all()
    now = datetime.now()
    for message in messages:
        message.is_read = True
        message.read_at = now
    db.commit()
    return ok({"count": len(messages)}, message="全部消息已标记为已读")


@router.put("/{message_id}/read", summary="标记单条已读")
def read_message(
    message_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    message = db.scalar(
        select(Message).where(Message.id == message_id, Message.user_id == user.id)
    )
    if message is None:
        raise HTTPException(status_code=404, detail="消息不存在")
    if not message.is_read:
        message.is_read = True
        message.read_at = datetime.now()
        db.commit()
        db.refresh(message)
    return ok(message_item(message), message="已标记为已读")

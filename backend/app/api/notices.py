"""公告前台接口（NTC-01 / NTC-02）。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import format_dt
from app.core.response import ok, ok_page
from app.models.notice import Notice
from app.models.user import User

router = APIRouter(prefix="/notices", tags=["公告"])


def notice_brief(notice: Notice, publisher: User | None) -> dict:
    content = notice.content or ""
    return {
        "id": notice.id,
        "title": notice.title,
        "summary": content[:100] + ("…" if len(content) > 100 else ""),
        "publisher_name": publisher.username if publisher else "就业办",
        "published_at": format_dt(notice.published_at or notice.created_at),
    }


@router.get("", summary="已发布公告列表")
def list_notices(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    keyword: str | None = Query(None, max_length=50),
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    conditions = [Notice.status == "published"]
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
    items = [notice_brief(notice, publisher) for notice, publisher in rows]
    return ok_page(items, page, page_size, total)


@router.get("/{notice_id}", summary="公告详情")
def get_notice(
    notice_id: int,
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    notice = db.get(Notice, notice_id)
    if notice is None or (notice.status != "published" and user.role != "admin"):
        raise HTTPException(status_code=404, detail="公告不存在或已下架")
    publisher = db.get(User, notice.publisher_id) if notice.publisher_id else None
    return ok(
        {
            "id": notice.id,
            "title": notice.title,
            "content": notice.content,
            "status": notice.status,
            "publisher_name": publisher.username if publisher else "就业办",
            "published_at": format_dt(notice.published_at or notice.created_at),
        }
    )

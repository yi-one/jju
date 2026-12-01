"""系统接口：健康检查、当前网络信息、分类字典。"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.database import get_db
from app.core.response import ok
from app.models.category import Category
from app.models.user import User

router = APIRouter(prefix="/system", tags=["系统"])


@router.get("/health", summary="健康检查")
def health():
    return ok(
        {
            "status": "ok",
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "db": "sqlite" if settings.is_sqlite else "mysql",
            "token_store": settings.TOKEN_STORE,
        }
    )


@router.get("/context", summary="当前请求的网络信息")
def context(request: Request):
    return ok(
        {
            "client_ip": getattr(request.state, "client_ip", None),
            "ip_whitelist_enabled": settings.IP_WHITELIST_ENABLED,
            "allowed_networks": settings.allowed_networks,
        }
    )


@router.get("/directions", summary="岗位方向字典")
def directions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items = db.scalars(
        select(Category).where(Category.type == "direction", Category.status == "active").order_by(Category.sort)
    ).all()
    return ok([{"id": c.id, "name": c.name, "sort": c.sort} for c in items])

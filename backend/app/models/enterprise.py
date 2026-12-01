"""企业档案表（V1 只做注册入审核队列）。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Enterprise(Base):
    __tablename__ = "enterprise"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    credit_code: Mapped[str | None] = mapped_column(String(32), default=None)
    intro: Mapped[str | None] = mapped_column(Text, default=None)
    scale: Mapped[str | None] = mapped_column(String(50), default=None)
    industry: Mapped[str | None] = mapped_column(String(50), default=None)
    logo_url: Mapped[str | None] = mapped_column(String(255), default=None)
    contact_person: Mapped[str | None] = mapped_column(String(50), default=None)
    contact_phone: Mapped[str | None] = mapped_column(String(20), default=None)
    audit_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    audit_remark: Mapped[str | None] = mapped_column(String(255), default=None)
    audited_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"), default=None)
    audited_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    __table_args__ = (Index("idx_enterprise_audit", "audit_status"),)

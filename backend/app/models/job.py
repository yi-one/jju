"""岗位表（V2 学生端岗位浏览、收藏与投递）。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Job(Base):
    __tablename__ = "job"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    enterprise_id: Mapped[int] = mapped_column(ForeignKey("enterprise.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    job_type: Mapped[str] = mapped_column(String(16), nullable=False, default="campus")
    direction: Mapped[str | None] = mapped_column(String(50), default=None)
    city: Mapped[str | None] = mapped_column(String(50), default=None)
    salary_min: Mapped[int | None] = mapped_column(Integer, default=None)
    salary_max: Mapped[int | None] = mapped_column(Integer, default=None)
    education: Mapped[str | None] = mapped_column(String(50), default=None)
    responsibility: Mapped[str | None] = mapped_column(Text, default=None)
    requirement: Mapped[str | None] = mapped_column(Text, default=None)
    audit_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    audit_remark: Mapped[str | None] = mapped_column(String(255), default=None)
    audited_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"), default=None)
    audited_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="on")
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    __table_args__ = (
        Index("idx_job_enterprise", "enterprise_id"),
        Index("idx_job_type", "job_type"),
        Index("idx_job_direction", "direction"),
        Index("idx_job_city", "city"),
        Index("idx_job_audit_status", "audit_status"),
        Index("idx_job_status", "status"),
        Index("idx_job_salary_min", "salary_min"),
    )

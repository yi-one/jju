"""学生档案表（V1 只落学号与基本身份信息，岗位意向字段 V2 再补）。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StudentProfile(Base):
    __tablename__ = "student_profile"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), unique=True, nullable=False)
    student_no: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    college: Mapped[str | None] = mapped_column(String(100), default=None)
    major: Mapped[str | None] = mapped_column(String(100), default=None)
    grade: Mapped[str | None] = mapped_column(String(10), default=None)
    intend_city: Mapped[str | None] = mapped_column(String(50), default=None)
    intend_direction: Mapped[str | None] = mapped_column(String(50), default=None)
    salary_expect_min: Mapped[int | None] = mapped_column(Integer, default=None)
    salary_expect_max: Mapped[int | None] = mapped_column(Integer, default=None)
    resume_file_path: Mapped[str | None] = mapped_column(String(255), default=None)
    self_introduction: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    __table_args__ = (Index("idx_student_major", "major"),)

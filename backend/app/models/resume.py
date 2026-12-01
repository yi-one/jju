"""学生附件简历（V5）：一名学生可保留多份历史文件，只有一份为当前简历。"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ResumeFile(Base):
    __tablename__ = "resume_file"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("student_profile.id"), nullable=False
    )
    original_name: Mapped[str] = mapped_column(String(200), nullable=False)
    # 相对 backend/ 的存储路径，例如 data/resumes/1/8f3c.pdf
    stored_path: Mapped[str] = mapped_column(String(300), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(120), default=None)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_resume_student", "student_id"),
        Index("idx_resume_current", "student_id", "is_current"),
    )

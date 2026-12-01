"""往届就业明细表（V5 分析专区，模拟数据集）。"""
from sqlalchemy import Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AlumniEmployment(Base):
    """往届毕业生就业去向明细。

    数据为按公开就业质量报告统计特征构造的模拟数据，不含任何真实学生身份信息。
    """

    __tablename__ = "alumni_employment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    student_code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    grade: Mapped[int] = mapped_column(Integer, nullable=False)
    college: Mapped[str] = mapped_column(String(50), nullable=False, default="计算机与大数据科学学院")
    major: Mapped[str] = mapped_column(String(50), nullable=False)
    employment_status: Mapped[str] = mapped_column(String(20), nullable=False)
    job_title: Mapped[str | None] = mapped_column(String(100), default=None)
    industry: Mapped[str | None] = mapped_column(String(50), default=None)
    region: Mapped[str | None] = mapped_column(String(20), default=None)
    city: Mapped[str | None] = mapped_column(String(50), default=None)
    salary_month: Mapped[int | None] = mapped_column(Integer, default=None)
    major_relevant: Mapped[str | None] = mapped_column(String(10), default=None)
    study_target: Mapped[str | None] = mapped_column(String(20), default=None)
    data_note: Mapped[str] = mapped_column(
        String(100), nullable=False, default="模拟构造，仅用于课程演示"
    )
    source_batch: Mapped[str] = mapped_column(String(50), nullable=False, default="")

    __table_args__ = (
        Index("idx_alumni_grade", "grade"),
        Index("idx_alumni_major", "major"),
        Index("idx_alumni_status", "employment_status"),
        Index("idx_alumni_region", "region"),
        Index("idx_alumni_industry", "industry"),
    )

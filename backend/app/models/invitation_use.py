"""邀请码使用记录表（V3 邀请码使用记录）。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class InvitationUse(Base):
    __tablename__ = "invitation_use"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code_id: Mapped[int] = mapped_column(ForeignKey("invitation_code.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    __table_args__ = (
        Index("idx_invitation_use_code", "code_id"),
        Index("idx_invitation_use_user", "user_id"),
    )

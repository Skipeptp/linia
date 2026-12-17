from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import User


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("status IN ('planned','in_progress','completed','cancelled')", name="lesson_status"),
        Index("one_active_booking_per_slot", "slot_id", unique=True,
              postgresql_where=text("status IN ('planned','in_progress')")),
        Index("lessons_tutor_start", "tutor_id", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("slots.id"), index=True)
    tutor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    booked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    topic: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(15), default="planned")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reminded_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    debited: Mapped[bool | None]
    balance_after: Mapped[int | None]
    tutor: Mapped[User] = relationship(lazy="selectin")
    participants: Mapped[list["LessonParticipant"]] = relationship(
        lazy="selectin", order_by="LessonParticipant.user_id", cascade="all, delete-orphan",
    )


class LessonParticipant(Base):
    __tablename__ = "lesson_participants"

    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)
    user: Mapped[User] = relationship(lazy="selectin")

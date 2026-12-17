from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Slot(Base):
    __tablename__ = "slots"
    __table_args__ = (
        CheckConstraint("start_at < end_at", name="slot_positive_duration"),
        ExcludeConstraint(("tutor_id", "="), (text("tstzrange(start_at, end_at, '[)')"), "&&"),
                          name="tutor_slots_do_not_overlap", where=text("deleted_at IS NULL")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tutor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    topic: Mapped[str] = mapped_column(String(160))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

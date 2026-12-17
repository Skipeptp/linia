from datetime import datetime

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.board import BoardFile

homework_files = Table(
    "homework_files", Base.metadata,
    Column("homework_id", Integer, ForeignKey("homeworks.id", ondelete="CASCADE"), primary_key=True),
    Column("file_id", Integer, ForeignKey("board_files.id"), primary_key=True, index=True),
)
submission_files = Table(
    "submission_files", Base.metadata,
    Column("homework_id", Integer, ForeignKey("homework_submissions.homework_id", ondelete="CASCADE"), primary_key=True),
    Column("file_id", Integer, ForeignKey("board_files.id"), primary_key=True, index=True),
)


class Homework(Base):
    __tablename__ = "homeworks"

    id: Mapped[int] = mapped_column(primary_key=True)
    tutor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    text: Mapped[str] = mapped_column(String(6000))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    files: Mapped[list[BoardFile]] = relationship(secondary=homework_files, lazy="selectin", order_by=BoardFile.id)
    submission: Mapped["HomeworkSubmission | None"] = relationship(
        lazy="selectin", cascade="all, delete-orphan", single_parent=True,
    )


class HomeworkSubmission(Base):
    __tablename__ = "homework_submissions"
    __table_args__ = (CheckConstraint("grade BETWEEN 1 AND 5", name="homework_grade"),)

    homework_id: Mapped[int] = mapped_column(ForeignKey("homeworks.id", ondelete="CASCADE"), primary_key=True)
    text: Mapped[str] = mapped_column(String(6000))
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    passed: Mapped[bool | None]
    grade: Mapped[int | None]
    comment: Mapped[str | None] = mapped_column(String(2000))
    files: Mapped[list[BoardFile]] = relationship(secondary=submission_files, lazy="selectin", order_by=BoardFile.id)

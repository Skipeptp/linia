from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Board(Base):
    __tablename__ = "boards"

    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    background: Mapped[str] = mapped_column(String(10), default="grid")
    revision: Mapped[int] = mapped_column(default=0)


class BoardElement(Base):
    __tablename__ = "board_elements"
    __table_args__ = (Index("board_elements_order", "lesson_id", "position"),)

    lesson_id: Mapped[int] = mapped_column(ForeignKey("boards.lesson_id", ondelete="CASCADE"), primary_key=True)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    position: Mapped[int]
    data: Mapped[dict] = mapped_column(JSONB)
    active: Mapped[bool] = mapped_column(default=True)


class BoardOperation(Base):
    __tablename__ = "board_operations"
    __table_args__ = (UniqueConstraint("lesson_id", "author_id", "op_id", name="board_op_once"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("boards.lesson_id", ondelete="CASCADE"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    op_id: Mapped[UUID]
    action: Mapped[str] = mapped_column(String(15))
    changes: Mapped[list[dict]] = mapped_column(JSONB)
    state: Mapped[str] = mapped_column(String(12), default="applied")
    undone_at: Mapped[int | None]


class BoardFile(Base):
    __tablename__ = "board_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id"), index=True)
    key: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(200))
    mime: Mapped[str] = mapped_column(String(40))
    pages: Mapped[int | None]
    shared_page: Mapped[int | None]

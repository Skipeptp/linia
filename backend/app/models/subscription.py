from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint("lessons > 0", name="subscription_lesson_count"),
        CheckConstraint("price > 0", name="subscription_price"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tutor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    lessons: Mapped[int]
    price: Mapped[int]


class StudentBalance(Base):
    __tablename__ = "student_balances"
    __table_args__ = (
        ForeignKeyConstraint(["tutor_id", "student_id"], ["tutor_students.tutor_id", "tutor_students.student_id"]),
        CheckConstraint("balance >= 0", name="student_balance_non_negative"),
    )

    tutor_id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    balance: Mapped[int] = mapped_column(default=0)

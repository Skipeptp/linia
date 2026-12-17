from sqlalchemy import and_, select

from app.models import Payment, StudentBalance, Subscription, TutorStudent, User


async def packages(db, user):
    query = select(Subscription, User).join(User, User.id == Subscription.tutor_id)
    if user.role == "tutor":
        query = query.where(Subscription.tutor_id == user.id)
    else:
        query = query.join(TutorStudent, and_(TutorStudent.tutor_id == Subscription.tutor_id,
                                             TutorStudent.student_id == user.id))
    return (await db.execute(query.order_by(Subscription.id))).all()


async def balances(db, user):
    own = TutorStudent.tutor_id if user.role == "tutor" else TutorStudent.student_id
    other = TutorStudent.student_id if user.role == "tutor" else TutorStudent.tutor_id
    query = (select(TutorStudent, User, StudentBalance.balance)
             .join(User, User.id == other)
             .outerjoin(StudentBalance, and_(StudentBalance.tutor_id == TutorStudent.tutor_id,
                                             StudentBalance.student_id == TutorStudent.student_id))
             .where(own == user.id).order_by(TutorStudent.id))
    return (await db.execute(query)).all()


async def for_pair(db, tutor_id, student_id):
    relation = await db.scalar(select(TutorStudent.id).where(
        TutorStudent.tutor_id == tutor_id, TutorStudent.student_id == student_id,
    ).with_for_update())
    if relation is None:
        return None
    balance = await db.get(StudentBalance, (tutor_id, student_id), populate_existing=True)
    if balance is None:
        balance = StudentBalance(tutor_id=tutor_id, student_id=student_id, balance=0)
        db.add(balance)
    return balance


async def receipt(db, student_id, request_id):
    return await db.scalar(select(Payment).where(Payment.student_id == student_id, Payment.request_id == request_id))

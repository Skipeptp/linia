from sqlalchemy import select, update

from app.models import Board, BoardElement, BoardOperation


async def get(db, lesson_id):
    return await db.get(Board, lesson_id)


async def active_elements(db, lesson_id):
    return list(await db.scalars(select(BoardElement).where(
        BoardElement.lesson_id == lesson_id, BoardElement.active.is_(True),
    ).order_by(BoardElement.position)))


async def repeated(db, lesson_id, author_id, op_id):
    return await db.scalar(select(BoardOperation.id).where(
        BoardOperation.lesson_id == lesson_id, BoardOperation.author_id == author_id,
        BoardOperation.op_id == op_id,
    )) is not None


async def history(db, lesson_id, author_id, undo):
    state = "applied" if undo else "undone"
    order = BoardOperation.id.desc() if undo else BoardOperation.undone_at.desc()
    return await db.scalar(select(BoardOperation).where(
        BoardOperation.lesson_id == lesson_id, BoardOperation.author_id == author_id,
        BoardOperation.state == state, BoardOperation.changes != [],
    ).order_by(order).limit(1))


async def discard_redo(db, lesson_id, author_id):
    await db.execute(update(BoardOperation).where(
        BoardOperation.lesson_id == lesson_id, BoardOperation.author_id == author_id,
        BoardOperation.state == "undone",
    ).values(state="discarded", undone_at=None))


async def references_file(db, lesson_id, file_id):
    return await db.scalar(select(BoardElement.id).where(
        BoardElement.lesson_id == lesson_id, BoardElement.data["file_id"].as_integer() == file_id,
    ).limit(1)) is not None

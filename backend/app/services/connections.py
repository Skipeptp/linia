from app.core.deps import require_role
from app.core.errors import fail
from app.core.security import now
from app.models import StudentNote
from app.repositories import lesson as lessons, user as users
from app.services import lesson as lesson_service
from app.services.user import display_name


def subjects_for(user, relation, other):
    if user.role == "student":
        return other.profile.subjects
    if relation.subject:
        return [relation.subject]
    return user.profile.subjects if len(user.profile.subjects) == 1 else []


def row_view(user, relation, other, balance, upcoming, completed):
    return {"id": relation.id, "user_id": other.id, "name": display_name(other),
            "grade": other.profile.grade, "subjects": subjects_for(user, relation, other),
            "next_lesson": lesson_service.present(upcoming[other.id]) if other.id in upcoming else None,
            "completed": completed.get(other.id, 0), "status": relation.status, "balance": balance or 0}


async def list_connections(db, user, q, subject, status):
    results = await users.connections(db, user, status=status)
    selected = [(relation, other, balance) for relation, other, balance in results
                if q.casefold().strip() in display_name(other).casefold()
                and (not subject or subject in subjects_for(user, relation, other))]
    upcoming, completed = await lessons.for_connections(db, user, [other.id for _, other, _ in selected], now())
    return {"items": [row_view(user, relation, other, balance, upcoming, completed)
                      for relation, other, balance in selected]}


async def own_connection(db, user, relation_id):
    results = await users.connections(db, user, relation_id)
    if not results:
        fail(404, "Связь не найдена")
    return results[0]


def note_view(note):
    return {"id": note.id, "text": note.text, "created_at": note.created_at}


async def detail(db, user, relation_id):
    relation, other, balance = await own_connection(db, user, relation_id)
    upcoming, completed = await lessons.for_connections(db, user, [other.id], now())
    data = row_view(user, relation, other, balance, upcoming, completed)
    if user.role == "tutor":
        data["notes"] = [note_view(note) for note in await users.notes(db, relation_id, user.id)]
    return data


async def edit(db, user, relation_id, input):
    require_role(user, "tutor")
    relation, _, _ = await own_connection(db, user, relation_id)
    if input.status is not None:
        relation.status = input.status
    if "subject" in input.model_fields_set:
        if input.subject is not None and input.subject not in user.profile.subjects:
            fail(422, "Выберите предмет из своего профиля")
        relation.subject = input.subject
    await db.commit()
    return await detail(db, user, relation_id)


async def add_note(db, user, relation_id, input):
    require_role(user, "tutor")
    await own_connection(db, user, relation_id)
    note = StudentNote(connection_id=relation_id, author_id=user.id, text=input.text, created_at=now())
    db.add(note)
    await db.commit()
    return note_view(note)

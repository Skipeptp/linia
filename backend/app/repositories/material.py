from sqlalchemy import or_, select

from app.models import Material


async def list_owned(db, owner_id, query, tag):
    statement = select(Material).where(Material.owner_id == owner_id)
    if query:
        statement = statement.where(or_(Material.title.icontains(query, autoescape=True),
                                        Material.text.icontains(query, autoescape=True)))
    if tag:
        statement = statement.where(Material.tags.contains([tag]))
    return list(await db.scalars(statement.order_by(Material.id.desc())))

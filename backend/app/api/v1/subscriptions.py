from fastapi import APIRouter

from app.core.deps import CurrentUser, DB
from app.schemas.subscription import SubscriptionCreate
from app.services import payment

router = APIRouter(prefix="/subscriptions", tags=["Абонементы"])


@router.get("")
async def list_packages(user: CurrentUser, db: DB):
    return await payment.list_packages(db, user)


@router.post("", status_code=201)
async def create(data: SubscriptionCreate, user: CurrentUser, db: DB):
    return await payment.create_package(db, user, data)

from fastapi import APIRouter

from app.core.deps import CurrentUser, DB
from app.schemas.subscription import Purchase
from app.services import payment

router = APIRouter(prefix="/payments", tags=["Оплата"])


@router.post("/mock")
async def mock(data: Purchase, user: CurrentUser, db: DB):
    return await payment.purchase(db, user, data)

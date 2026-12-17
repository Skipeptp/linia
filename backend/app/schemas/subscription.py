from uuid import UUID

from pydantic import Field

from app.schemas.slot import Topic
from app.schemas.user import Input


class SubscriptionCreate(Input):
    title: Topic
    lessons: int = Field(ge=1, le=100)
    price: int = Field(ge=1, le=10_000_000)


class Purchase(Input):
    subscription_id: int = Field(gt=0)
    request_id: UUID

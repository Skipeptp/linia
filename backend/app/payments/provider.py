from typing import Protocol
from uuid import UUID


class PaymentProvider(Protocol):
    async def charge(self, *, amount: int, request_id: UUID) -> str:
        """Возвращает идентификатор подтверждённого платежа."""
        ...

from uuid import UUID


class MockPaymentProvider:
    async def charge(self, *, amount: int, request_id: UUID) -> str:
        return f"mock-{request_id}"

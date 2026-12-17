import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import router
from app.core.errors import validation_error
from app.config import settings
from app.database import engine
from app.health import router as health
from app.realtime.room_ws import router as room_ws
from app.realtime.user_ws import router as user_ws
from app.services.notification import poll


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(poll())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        await engine.dispose()


app = FastAPI(title="линия.", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.origins, allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type"],
)
app.include_router(health)
app.include_router(router)
app.include_router(room_ws)
app.include_router(user_ws)
app.add_exception_handler(RequestValidationError, validation_error)

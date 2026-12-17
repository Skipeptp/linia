from fastapi import APIRouter, Depends

from app.api.v1 import analytics, auth, board, chat, files, homeworks, lessons, materials, notifications, payments, slots, subscriptions, users
from app.core.deps import browser_origin

router = APIRouter(prefix="/api/v1", dependencies=[Depends(browser_origin)])
router.include_router(auth.router)
router.include_router(users.router)
router.include_router(slots.router)
router.include_router(lessons.router)
router.include_router(board.router)
router.include_router(files.router)
router.include_router(materials.router)
router.include_router(homeworks.router)
router.include_router(subscriptions.router)
router.include_router(payments.router)
router.include_router(notifications.router)
router.include_router(chat.router)
router.include_router(analytics.router)

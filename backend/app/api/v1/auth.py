from fastapi import APIRouter, Request, Response

from app.core.deps import CurrentUser, DB
from app.core.security import ACCESS, REFRESH, clear_tokens, set_tokens
from app.schemas.user import Login, PasswordChange, Register
from app.services import auth
from app.services.user import profile

router = APIRouter(prefix="/auth", tags=["Аккаунт"])


@router.post("/register", status_code=201)
async def register(data: Register, response: Response, db: DB):
    user, login = await auth.register(db, data)
    set_tokens(response, login)
    return profile(user)


@router.post("/login")
async def login(data: Login, request: Request, response: Response, db: DB):
    user, active = await auth.sign_in(db, data, request.client.host if request.client else "local")
    set_tokens(response, active)
    return profile(user)


@router.post("/refresh")
async def refresh(request: Request, response: Response, db: DB):
    active = await auth.refresh(db, request.cookies.get(REFRESH))
    set_tokens(response, active)
    return {"ok": True}


@router.post("/logout", status_code=204)
async def logout(request: Request, db: DB):
    await auth.sign_out(db, request.cookies.get(REFRESH), request.cookies.get(ACCESS))
    response = Response(status_code=204)
    clear_tokens(response)
    return response


@router.post("/password", status_code=204)
async def password(data: PasswordChange, user: CurrentUser, db: DB):
    active = await auth.change_password(db, user, data)
    response = Response(status_code=204)
    set_tokens(response, active)
    return response

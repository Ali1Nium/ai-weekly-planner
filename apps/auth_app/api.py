# apps/auth_app/api.py
from ninja_extra import api_controller, route
from ninja import Router
from .schemas import RegisterIn, LoginIn, TokenOut
from .services import register_user, login_user
from apps.core.exceptions import AppError
from ninja.responses import Response

router = Router()


@router.post("/register", response=TokenOut)
async def register(request, payload: RegisterIn):
    try:
        token = await register_user(payload.phone_number, payload.password)
        return TokenOut(access_token=token)
    except AppError as e:
        return Response({"detail": e.message}, status=e.status_code)


@router.post("/login", response=TokenOut)
async def login(request, payload: LoginIn):
    try:
        token = await login_user(payload.phone_number, payload.password)
        return TokenOut(access_token=token)
    except AppError as e:
        return Response({"detail": e.message}, status=e.status_code)
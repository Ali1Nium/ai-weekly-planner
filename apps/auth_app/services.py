# apps/auth_app/services.py
from django.contrib.auth import authenticate
from apps.auth_app.models import User
from apps.core.auth import create_access_token
from apps.core.exceptions import AppError
from asgiref.sync import sync_to_async

async def register_user(phone_number: str, password: str) -> str:
    exists = await User.objects.filter(phone_number=phone_number).aexists()
    if exists:
        raise AppError(409, "Phone number already registered")

    user = await sync_to_async(User.objects.create_user)(
        phone_number=phone_number,
        password=password
    )

    return create_access_token(user.id)


async def login_user(phone_number: str, password: str) -> str:
    try:
        user = await User.objects.aget(phone_number=phone_number, is_active=True)
    except User.DoesNotExist:
        raise AppError(401, "Invalid credentials")
    if not user.check_password(password):
        raise AppError(401, "Invalid credentials")
    return create_access_token(user.id)
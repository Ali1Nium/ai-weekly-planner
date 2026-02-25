from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from django.conf import settings
from ninja.security import HttpBearer

from apps.auth_app.models import User


ALGORITHM = settings.ALGORITHM
JWT_SECRET = settings.JWT_SECRET


# =========================
# CREATE ACCESS TOKEN
# =========================

def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(days=settings.JWT_EXPIRY_DAYS),
        "type": "access",
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)

    # PyJWT در نسخه‌های جدید str برمی‌گردونه
    # ولی برای اطمینان:
    if isinstance(token, bytes):
        token = token.decode("utf-8")

    return token


# =========================
# DECODE TOKEN
# =========================

def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[ALGORITHM],
        )

        if payload.get("type") != "access":
            return None

        return payload

    except ExpiredSignatureError:
        return None
    except InvalidTokenError:
        return None


# =========================
# AUTH CLASS FOR NINJA
# =========================

class JWTAuth(HttpBearer):
    async def authenticate(self, request, token: str):
        payload = decode_token(token)

        if not payload:
            return None

        try:
            user = await User.objects.aget(
                id=int(payload["sub"]),
                is_active=True,
            )
            return user

        except User.DoesNotExist:
            return None
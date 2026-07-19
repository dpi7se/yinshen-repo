"""密码哈希、JWT、Cookie 签名"""
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


from itsdangerous import BadSignature, URLSafeTimedSerializer

_cookie_serializer: URLSafeTimedSerializer | None = None


def get_cookie_serializer() -> URLSafeTimedSerializer:
    global _cookie_serializer
    if _cookie_serializer is None:
        _cookie_serializer = URLSafeTimedSerializer(settings.SECRET_KEY, salt="yinshen")
    return _cookie_serializer


def sign_cookie_value(value: str) -> str:
    return get_cookie_serializer().dumps(value)


def verify_cookie_value(signed: str, max_age: int | None = None) -> str | None:
    try:
        return get_cookie_serializer().loads(signed, max_age=max_age)
    except BadSignature:
        return None

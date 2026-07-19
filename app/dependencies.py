"""FastAPI 公共依赖"""
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security import create_access_token, decode_access_token

DBSession = Annotated[AsyncSession, Depends(get_db)]


def _redirect_to_login() -> HTTPException:
    """构造重定向到登录页的 HTTPException（FastAPI 标准做法）"""
    return HTTPException(
        status_code=status.HTTP_303_SEE_OTHER,
        headers={"Location": "/admin/login"},
    )


def _forbidden() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="权限不足",
    )


async def get_current_user(
    request: Request,
    db: DBSession,
) -> User | None:
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    user_id = payload["sub"]
    result = await db.execute(select(User).where(User.id == int(user_id)))
    return result.scalar_one_or_none()


async def require_user(
    request: Request,
    db: DBSession,
) -> User:
    """要求已登录，否则重定向到登录页"""
    user = await get_current_user(request, db)
    if user is None:
        raise _redirect_to_login()
    return user


async def require_super_admin(
    request: Request,
    db: DBSession,
) -> User:
    user = await get_current_user(request, db)
    if user is None:
        raise _redirect_to_login()
    if not user.is_super_admin:
        raise _forbidden()
    return user


def set_session_cookie(response: Response, user_id: int) -> None:
    token = create_access_token({"sub": str(user_id)})
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # 生产环境应通过环境变量开启
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(settings.SESSION_COOKIE_NAME, path="/")


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# 类型别名，方便路由签名
CurrentUser = Annotated[User, Depends(require_user)]
SuperAdmin = Annotated[User, Depends(require_super_admin)]

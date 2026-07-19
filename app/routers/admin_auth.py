"""后台登录/登出"""
from datetime import datetime, timezone

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.dependencies import DBSession, clear_session_cookie, get_client_ip, set_session_cookie
from app.models import User
from app.security import verify_password
from app.services.login_rate_limiter import login_rate_limiter

router = APIRouter()


@router.get("/admin/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str | None = None):
    return request.app.state.templates.TemplateResponse(
        "admin/login.html",
        {"request": request, "error": error},
    )


@router.post("/admin/login")
async def login_submit(
    request: Request,
    db: DBSession,
    username: str = Form(...),
    password: str = Form(...),
):
    ip = get_client_ip(request)

    if login_rate_limiter.is_locked(ip):
        remaining = login_rate_limiter.remaining_lock_seconds(ip)
        return _login_failed(request, f"登录尝试过多，请 {remaining} 秒后再试")

    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(password, user.password_hash):
        login_rate_limiter.record_failure(ip)
        return _login_failed(request, "用户名或密码错误")

    login_rate_limiter.reset(ip)
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    response = RedirectResponse(url="/admin", status_code=303)
    set_session_cookie(response, user.id)
    return response


@router.post("/admin/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/admin/login", status_code=303)
    clear_session_cookie(response)
    return response


def _login_failed(request: Request, msg: str) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(
        "admin/login.html",
        {"request": request, "error": msg},
        status_code=401,
    )

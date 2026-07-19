"""用户管理（仅超级管理员）"""
from __future__ import annotations

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.dependencies import SuperAdmin, DBSession
from app.models import User
from app.security import hash_password

router = APIRouter(prefix="/admin")


@router.get("/users", response_class=HTMLResponse)
async def users_page(
    request: Request,
    user: SuperAdmin,
    db: DBSession,
):
    users = (await db.execute(select(User).order_by(User.created_at))).scalars().all()
    return request.app.state.templates.TemplateResponse(
        "admin/users.html",
        {"request": request, "user": user, "users": users, "active_nav": "users"},
    )


@router.post("/users")
async def create_user(
    request: Request,
    user: SuperAdmin,
    db: DBSession,
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
):
    existing = await db.execute(select(User).where(User.username == username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名已存在")
    if role not in ("super_admin", "uploader"):
        raise HTTPException(status_code=400, detail="无效的角色")

    new_user = User(
        username=username,
        password_hash=hash_password(password),
        role=role,
        must_change_password=False,
    )
    db.add(new_user)
    await db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@router.post("/users/{user_id}/reset-password")
async def reset_password(
    user_id: int,
    user: SuperAdmin,
    db: DBSession,
    new_password: str = Form(...),
):
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    target.password_hash = hash_password(new_password)
    target.must_change_password = True
    await db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@router.post("/users/{user_id}/delete")
async def delete_user(
    user_id: int,
    user: SuperAdmin,
    db: DBSession,
):
    if user_id == user.id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    await db.delete(target)
    await db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)

"""分享链接下载流程"""
from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.dependencies import DBSession
from app.models import ShareLink
from app.services.download_service import (
    get_link_with_file,
    is_verified,
    link_status,
    set_verified_cookie,
    stream_file,
)
from app.services.share_link_service import verify_link_password

router = APIRouter()


@router.get("/s/{token}", response_class=HTMLResponse)
async def share_link_page(token: str, request: Request, db: DBSession):
    """分享链接页：根据状态显示不同视图"""
    pair = await get_link_with_file(db, token)
    if pair is None:
        return _render_invalid(request, "链接不存在或已被删除")

    link, pf = pair
    status = link_status(link)

    if status == "expired":
        return _render_invalid(request, "链接已过期")
    if status == "over_quota":
        return _render_invalid(request, "链接已达到最大下载次数")

    # 有密码且未验证 → 显示验证码输入页
    if link.password_hash is not None and not is_verified(request, link):
        return request.app.state.templates.TemplateResponse(
            "public/share_verify.html",
            {"request": request, "token": token, "error": None},
        )

    # 公开链接或已验证 → 显示下载准备页
    return request.app.state.templates.TemplateResponse(
        "public/share_ready.html",
        {
            "request": request,
            "token": token,
            "filename": pf.original_filename,
            "file_size": pf.file_size,
            "platform": pf.platform.name if pf.platform else "未知",
            "is_public": link.is_public,
            "label": link.label,
        },
    )


@router.post("/s/{token}/verify", response_class=HTMLResponse)
async def share_verify(
    token: str,
    request: Request,
    db: DBSession,
    password: str = Form(...),
):
    """提交验证码"""
    pair = await get_link_with_file(db, token)
    if pair is None:
        return _render_invalid(request, "链接不存在")

    link, pf = pair

    if not verify_link_password(link, password):
        return request.app.state.templates.TemplateResponse(
            "public/share_verify.html",
            {"request": request, "token": token, "error": "验证码错误"},
            status_code=401,
        )

    response = RedirectResponse(url=f"/s/{token}", status_code=303)
    set_verified_cookie(response, link)
    return response


@router.get("/s/{token}/download")
async def share_download(token: str, request: Request, db: DBSession):
    """流式下载文件"""
    pair = await get_link_with_file(db, token)
    if pair is None:
        return _render_invalid(request, "链接不存在")

    link, pf = pair
    status = link_status(link)
    if status == "expired":
        return _render_invalid(request, "链接已过期")
    if status == "over_quota":
        return _render_invalid(request, "链接已达到最大下载次数")

    if link.password_hash is not None and not is_verified(request, link):
        return RedirectResponse(url=f"/s/{token}", status_code=303)

    return await stream_file(db, link, pf, request)


def _render_invalid(request: Request, msg: str) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(
        "public/share_invalid.html",
        {"request": request, "message": msg},
        status_code=410,
    )

"""分享链接管理"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.dependencies import CurrentUser, DBSession, SuperAdmin
from app.models import PackageFile, ShareLink, Software, Version
from app.services.share_link_service import create_link

router = APIRouter(prefix="/admin")


@router.get("/share-links", response_class=HTMLResponse)
async def share_links_page(
    request: Request,
    user: CurrentUser,
    db: DBSession,
):
    stmt = (
        select(ShareLink)
        .options(
            selectinload(ShareLink.package_file).selectinload(PackageFile.platform),
            selectinload(ShareLink.version).selectinload(Version.files),
        )
        .order_by(ShareLink.created_at.desc())
    )
    if not user.is_super_admin:
        stmt = stmt.where(ShareLink.created_by == user.id)
    links = (await db.execute(stmt)).scalars().all()
    return request.app.state.templates.TemplateResponse(
        "admin/share_links.html",
        {"request": request, "user": user, "links": links, "active_nav": "share_links"},
    )


@router.post("/share-links")
async def create_share_link(
    request: Request,
    user: CurrentUser,
    db: DBSession,
    target_type: str = Form(...),  # file / version
    package_file_id: int | None = Form(None),
    version_id: int | None = Form(None),
    password: str = Form(""),
    expires_in_days: str = Form(""),  # 空=永久
    max_downloads: str = Form(""),  # 空=无限
    label: str = Form(""),
):
    # 归属校验
    if target_type == "file":
        if package_file_id is None:
            raise HTTPException(status_code=400, detail="缺少 package_file_id")
        pf = await _get_owned_file(db, package_file_id, user)
        file_id, ver_id = pf.id, None
    elif target_type == "version":
        if version_id is None:
            raise HTTPException(status_code=400, detail="缺少 version_id")
        await _get_owned_version(db, version_id, user)
        file_id, ver_id = None, version_id
    else:
        raise HTTPException(status_code=400, detail="无效的 target_type")

    expires_at = None
    if expires_in_days.strip():
        try:
            days = int(expires_in_days)
            expires_at = datetime.now(timezone.utc) + timedelta(days=days)
        except ValueError:
            raise HTTPException(status_code=400, detail="过期天数必须是整数")

    max_dl = None
    if max_downloads.strip():
        try:
            max_dl = int(max_downloads)
        except ValueError:
            raise HTTPException(status_code=400, detail="最大下载次数必须是整数")

    await create_link(
        db,
        package_file_id=file_id,
        version_id=ver_id,
        password=password or None,
        expires_at=expires_at,
        max_downloads=max_dl,
        label=label,
        created_by=user.id,
    )
    await db.commit()
    return RedirectResponse(url="/admin/share-links", status_code=303)


@router.post("/share-links/{link_id}/delete")
async def delete_share_link(
    link_id: int,
    user: CurrentUser,
    db: DBSession,
):
    link = await db.get(ShareLink, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="链接不存在")
    if not user.is_super_admin and link.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作")
    await db.delete(link)
    await db.commit()
    return RedirectResponse(url="/admin/share-links", status_code=303)


async def _get_owned_file(db, file_id: int, user) -> PackageFile:
    from sqlalchemy.orm import selectinload as _sel

    result = await db.execute(
        select(PackageFile)
        .options(_sel(PackageFile.version).selectinload(Version.software))
        .where(PackageFile.id == file_id)
    )
    pf = result.scalar_one_or_none()
    if pf is None:
        raise HTTPException(status_code=404, detail="文件不存在")
    if not user.is_super_admin and pf.version.software.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作此文件")
    return pf


async def _get_owned_version(db, version_id: int, user) -> Version:
    result = await db.execute(
        select(Version)
        .options(selectinload(Version.software))
        .where(Version.id == version_id)
    )
    ver = result.scalar_one_or_none()
    if ver is None:
        raise HTTPException(status_code=404, detail="版本不存在")
    if not user.is_super_admin and ver.software.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作此版本")
    return ver

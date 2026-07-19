"""软件管理后台：软件 CRUD + 版本管理 + 文件上传"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import CurrentUser, DBSession
from app.models import PackageFile, Platform, Software, Version
from app.services.share_link_service import create_public_link_for_file
from app.services.upload_service import (
    create_package_file_record,
    delete_package_file_from_disk,
    save_upload_to_platform,
)
from app.utils.storage import (
    generate_stored_filename,
    icon_abs_path,
    icon_dir,
    icon_relative_path,
    is_icon_extension_allowed,
)

router = APIRouter(prefix="/admin")


# ---------------- 软件列表 ----------------

@router.get("/softwares", response_class=HTMLResponse)
async def softwares_page(
    request: Request,
    user: CurrentUser,
    db: DBSession,
):
    stmt = (
        select(Software)
        .options(selectinload(Software.versions))
        .order_by(Software.created_at.desc())
    )
    if not user.is_super_admin:
        stmt = stmt.where(Software.created_by == user.id)
    result = await db.execute(stmt)
    softwares = result.scalars().all()
    return request.app.state.templates.TemplateResponse(
        "admin/softwares.html",
        {"request": request, "user": user, "softwares": softwares, "active_nav": "softwares"},
    )


# ---------------- 新建/编辑软件 ----------------

@router.get("/softwares/new", response_class=HTMLResponse)
async def new_software_page(
    request: Request,
    user: CurrentUser,
):
    return request.app.state.templates.TemplateResponse(
        "admin/software_form.html",
        {"request": request, "user": user, "software": None, "active_nav": "softwares"},
    )


@router.post("/softwares")
async def create_software(
    request: Request,
    user: CurrentUser,
    db: DBSession,
    name: str = Form(...),
    summary: str = Form(""),
    description: str = Form(""),
    is_published: str = Form(""),
):
    slug = slugify(name) or f"sw-{uuid.uuid4().hex[:8]}"
    # 防止 slug 重复
    existing = await db.execute(select(Software).where(Software.slug == slug))
    if existing.scalar_one_or_none():
        slug = f"{slug}-{uuid.uuid4().hex[:6]}"

    sw = Software(
        name=name,
        slug=slug,
        summary=summary,
        description=description,
        is_published=is_published == "on",
        created_by=user.id,
    )
    db.add(sw)
    await db.commit()
    return RedirectResponse(url=f"/admin/softwares/{sw.id}/edit", status_code=303)


@router.get("/softwares/{software_id}/edit", response_class=HTMLResponse)
async def edit_software_page(
    request: Request,
    software_id: int,
    user: CurrentUser,
    db: DBSession,
):
    sw = await _get_owned_software(db, software_id, user)
    return request.app.state.templates.TemplateResponse(
        "admin/software_form.html",
        {"request": request, "user": user, "software": sw, "active_nav": "softwares"},
    )


@router.post("/softwares/{software_id}")
async def update_software(
    request: Request,
    software_id: int,
    user: CurrentUser,
    db: DBSession,
    name: str = Form(...),
    summary: str = Form(""),
    description: str = Form(""),
    is_published: str = Form(""),
):
    sw = await _get_owned_software(db, software_id, user)
    sw.name = name
    sw.summary = summary
    sw.description = description
    sw.is_published = is_published == "on"
    await db.commit()
    return RedirectResponse(url=f"/admin/softwares/{software_id}/edit", status_code=303)


@router.post("/softwares/{software_id}/icon")
async def upload_icon(
    request: Request,
    software_id: int,
    user: CurrentUser,
    db: DBSession,
    icon: UploadFile = File(...),
):
    sw = await _get_owned_software(db, software_id, user)
    if not is_icon_extension_allowed(icon.filename or ""):
        return _icon_upload_fragment("图标格式不支持（仅 png/jpg/jpeg/webp/svg/gif）")

    icon_dir(sw.id).mkdir(parents=True, exist_ok=True)
    stored = generate_stored_filename(icon.filename or "icon.png")
    target = icon_abs_path(sw.id, stored)
    with target.open("wb") as f:
        while chunk := await icon.read(1024 * 1024):
            f.write(chunk)

    sw.icon_path = icon_relative_path(sw.id, stored)
    await db.commit()
    return _icon_upload_fragment("图标已更新", sw.icon_path)


@router.post("/softwares/{software_id}/delete")
async def delete_software(
    software_id: int,
    user: CurrentUser,
    db: DBSession,
):
    sw = await _get_owned_software(db, software_id, user)
    # 删除关联文件（落盘）
    for ver in sw.versions:
        for pf in ver.files:
            platform_code = pf.platform.code if pf.platform else "unknown"
            delete_package_file_from_disk(platform_code, pf.stored_filename)
    await db.delete(sw)
    await db.commit()
    return RedirectResponse(url="/admin/softwares", status_code=303)


# ---------------- 版本管理 ----------------

@router.get("/softwares/{software_id}/versions", response_class=HTMLResponse)
async def versions_page(
    request: Request,
    software_id: int,
    user: CurrentUser,
    db: DBSession,
):
    sw = await _get_owned_software(db, software_id, user)
    platforms = (await db.execute(select(Platform).order_by(Platform.id))).scalars().all()
    return request.app.state.templates.TemplateResponse(
        "admin/versions.html",
        {
            "request": request,
            "user": user,
            "software": sw,
            "platforms": platforms,
            "active_nav": "softwares",
        },
    )


@router.post("/softwares/{software_id}/versions")
async def create_version(
    request: Request,
    software_id: int,
    user: CurrentUser,
    db: DBSession,
    version_string: str = Form(...),
    release_notes: str = Form(""),
    is_published: str = Form(""),
):
    sw = await _get_owned_software(db, software_id, user)
    ver = Version(
        software_id=sw.id,
        version_string=version_string,
        release_notes=release_notes,
        is_published=is_published == "on",
    )
    db.add(ver)
    await db.commit()
    return RedirectResponse(url=f"/admin/softwares/{software_id}/versions", status_code=303)


@router.post("/softwares/{software_id}/versions/{version_id}/delete")
async def delete_version(
    software_id: int,
    version_id: int,
    user: CurrentUser,
    db: DBSession,
):
    sw = await _get_owned_software(db, software_id, user)
    result = await db.execute(
        select(Version)
        .options(selectinload(Version.files).selectinload(PackageFile.platform))
        .where(Version.id == version_id, Version.software_id == sw.id)
    )
    ver = result.scalar_one_or_none()
    if ver is None:
        raise HTTPException(status_code=404, detail="版本不存在")
    for pf in ver.files:
        platform_code = pf.platform.code if pf.platform else "unknown"
        delete_package_file_from_disk(platform_code, pf.stored_filename)
    await db.delete(ver)
    await db.commit()
    return RedirectResponse(url=f"/admin/softwares/{software_id}/versions", status_code=303)


# ---------------- 文件上传 ----------------

@router.post("/versions/{version_id}/files")
async def upload_file(
    request: Request,
    version_id: int,
    user: CurrentUser,
    db: DBSession,
    platform_id: int = Form(...),
    file: UploadFile = File(...),
    arch: str = Form(""),
    system_tags: str = Form(""),
):
    # 加载版本并校验归属
    result = await db.execute(
        select(Version)
        .options(selectinload(Version.software), selectinload(Version.files))
        .where(Version.id == version_id)
    )
    ver = result.scalar_one_or_none()
    if ver is None:
        raise HTTPException(status_code=404, detail="版本不存在")
    if not user.is_super_admin and ver.software.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作此版本")

    # 加载平台
    plat_result = await db.execute(select(Platform).where(Platform.id == platform_id))
    platform = plat_result.scalar_one_or_none()
    if platform is None:
        raise HTTPException(status_code=404, detail="平台不存在")

    try:
        stored_filename, size, file_hash = await save_upload_to_platform(file, platform)
    except ValueError as e:
        return _file_upload_fragment(str(e), success=False)

    tags = [t.strip() for t in system_tags.split(",") if t.strip()]
    pf = await create_package_file_record(
        db,
        version_id=ver.id,
        platform_id=platform.id,
        original_filename=file.filename or stored_filename,
        stored_filename=stored_filename,
        file_size=size,
        file_hash=file_hash,
        arch=arch or None,
        system_tags=tags,
    )
    # 自动生成公开分享链接
    await create_public_link_for_file(db, package_file_id=pf.id, created_by=user.id)
    await db.commit()

    return _file_upload_fragment(
        f"已上传：{pf.original_filename} ({size // 1024} KB)",
        success=True,
        file_id=pf.id,
    )


@router.post("/files/{file_id}/delete")
async def delete_file(
    file_id: int,
    user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(
        select(PackageFile)
        .options(selectinload(PackageFile.version).selectinload(Version.software))
        .where(PackageFile.id == file_id)
    )
    pf = result.scalar_one_or_none()
    if pf is None:
        raise HTTPException(status_code=404, detail="文件不存在")
    if not user.is_super_admin and pf.version.software.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作此文件")

    platform_code = pf.platform.code if pf.platform else "unknown"
    delete_package_file_from_disk(platform_code, pf.stored_filename)
    await db.delete(pf)
    await db.commit()
    return RedirectResponse(
        url=f"/admin/softwares/{pf.version.software_id}/versions", status_code=303
    )


# ---------------- 辅助 ----------------

async def _get_owned_software(db: AsyncSession, software_id: int, user) -> Software:
    result = await db.execute(
        select(Software)
        .options(
            selectinload(Software.versions).selectinload(Version.files).selectinload(PackageFile.platform)
        )
        .where(Software.id == software_id)
    )
    sw = result.scalar_one_or_none()
    if sw is None:
        raise HTTPException(status_code=404, detail="软件不存在")
    if not user.is_super_admin and sw.created_by != user.id:
        raise HTTPException(status_code=403, detail="无权操作此软件")
    return sw


def _icon_upload_fragment(msg: str, icon_path: str = "") -> HTMLResponse:
    return HTMLResponse(
        f'<div class="text-sm text-green-600 mt-2">{msg}</div>'
        + (f'<img src="{icon_path}" class="mt-2 max-w-24 max-h-24 rounded" />' if icon_path else "")
    )


def _file_upload_fragment(msg: str, success: bool, file_id: int | None = None) -> HTMLResponse:
    color = "text-green-600" if success else "text-red-600"
    extra = ""
    if success and file_id:
        extra = f'<input type="hidden" name="uploaded_file_id" value="{file_id}" />'
    return HTMLResponse(
        f'<div class="text-sm {color} mt-2">{msg}</div>{extra}'
    )

"""商店前台路由"""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.dependencies import DBSession
from app.models import Category, Platform, Software, Version, PackageFile, ShareLink

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    db: DBSession,
    platform: str | None = None,
    category: str | None = None,
):
    """首页：软件卡片网格，支持平台/分类筛选"""
    stmt = (
        select(Software)
        .options(
            selectinload(Software.versions).selectinload(Version.files).selectinload(PackageFile.platform),
            selectinload(Software.category),
        )
        .where(Software.is_published == True)  # noqa: E712
    )

    if category:
        stmt = stmt.join(Category).where(Category.slug == category)

    if platform:
        stmt = (
            stmt.join(Version, Version.software_id == Software.id)
            .join(PackageFile, PackageFile.version_id == Version.id)
            .join(Platform, PackageFile.platform_id == Platform.id)
            .where(Platform.code == platform)
            .distinct()
        )

    stmt = stmt.order_by(Software.created_at.desc())
    softwares = (await db.execute(stmt)).scalars().all()

    categories = (await db.execute(select(Category).order_by(Category.sort_order))).scalars().all()
    platforms = (await db.execute(select(Platform).order_by(Platform.id))).scalars().all()

    return request.app.state.templates.TemplateResponse(
        "public/index.html",
        {
            "request": request,
            "softwares": softwares,
            "categories": categories,
            "platforms": platforms,
            "current_platform": platform,
            "current_category": category,
        },
    )


@router.get("/category/{slug}", response_class=HTMLResponse)
async def by_category(slug: str, request: Request, db: DBSession):
    return await index(request, db, category=slug)


@router.get("/platform/{code}", response_class=HTMLResponse)
async def by_platform(code: str, request: Request, db: DBSession):
    return await index(request, db, platform=code)


@router.get("/p/{slug}", response_class=HTMLResponse)
async def software_detail(slug: str, request: Request, db: DBSession):
    """软件详情页"""
    stmt = (
        select(Software)
        .options(
            selectinload(Software.versions).selectinload(Version.files).selectinload(PackageFile.platform),
            selectinload(Software.category),
        )
        .where(Software.slug == slug, Software.is_published == True)  # noqa: E712
    )
    sw = (await db.execute(stmt)).scalar_one_or_none()
    if sw is None:
        return request.app.state.templates.TemplateResponse(
            "public/error.html",
            {"request": request, "code": 404, "message": "软件不存在或未发布"},
            status_code=404,
        )

    # 加载每个文件的公开分享链接 token
    file_ids = [pf.id for ver in sw.versions for pf in ver.files]
    public_links: dict[int, str] = {}
    if file_ids:
        link_stmt = select(ShareLink).where(
            ShareLink.package_file_id.in_(file_ids),
            ShareLink.is_public == True,  # noqa: E712
        )
        for link in (await db.execute(link_stmt)).scalars().all():
            public_links[link.package_file_id] = link.token

    # 找最新版本
    latest_version = max(sw.versions, key=lambda v: v.created_at, default=None) if sw.versions else None

    return request.app.state.templates.TemplateResponse(
        "public/software_detail.html",
        {
            "request": request,
            "software": sw,
            "latest_version": latest_version,
            "public_links": public_links,
        },
    )


@router.get("/search", response_class=HTMLResponse)
async def search(q: str, request: Request, db: DBSession):
    """搜索：按软件名/简介模糊匹配"""
    kw = f"%{q}%"
    stmt = (
        select(Software)
        .options(
            selectinload(Software.versions).selectinload(Version.files).selectinload(PackageFile.platform),
        )
        .where(
            Software.is_published == True,  # noqa: E712
            or_(Software.name.ilike(kw), Software.summary.ilike(kw)),
        )
        .order_by(Software.created_at.desc())
    )
    softwares = (await db.execute(stmt)).scalars().all()

    return request.app.state.templates.TemplateResponse(
        "public/index.html",
        {
            "request": request,
            "softwares": softwares,
            "categories": [],
            "platforms": [],
            "current_platform": None,
            "current_category": None,
            "search_query": q,
        },
    )

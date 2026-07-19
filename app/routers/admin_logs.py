"""下载日志查看（仅超级管理员）"""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.dependencies import DBSession, SuperAdmin
from app.models import DownloadLog, PackageFile, ShareLink

router = APIRouter(prefix="/admin")


@router.get("/logs", response_class=HTMLResponse)
async def logs_page(
    request: Request,
    user: SuperAdmin,
    db: DBSession,
    page: int = 1,
):
    page_size = 50
    offset = (max(1, page) - 1) * page_size

    stmt = (
        select(DownloadLog)
        .options(
            selectinload(DownloadLog.share_link),
            selectinload(DownloadLog.package_file).selectinload(PackageFile.platform),
        )
        .order_by(DownloadLog.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    logs = (await db.execute(stmt)).scalars().all()

    # 统计总数
    total = (await db.execute(select(func.count(DownloadLog.id)))).scalar() or 0

    return request.app.state.templates.TemplateResponse(
        "admin/logs.html",
        {
            "request": request,
            "user": user,
            "logs": logs,
            "page": page,
            "page_size": page_size,
            "total": total,
            "active_nav": "logs",
        },
    )

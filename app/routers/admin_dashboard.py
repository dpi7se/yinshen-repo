"""仪表盘 - 统计概览"""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select

from app.dependencies import CurrentUser, DBSession
from app.models import DownloadLog, PackageFile, ShareLink, Software

router = APIRouter()


@router.get("/admin", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    user: CurrentUser,
    db: DBSession,
):
    stats = {
        "softwares": (await db.execute(select(func.count(Software.id)))).scalar() or 0,
        "files": (await db.execute(select(func.count(PackageFile.id)))).scalar() or 0,
        "share_links": (await db.execute(select(func.count(ShareLink.id)))).scalar() or 0,
        "downloads": (await db.execute(select(func.count(DownloadLog.id)))).scalar() or 0,
    }
    return request.app.state.templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "user": user,
            "stats": stats,
            "active_nav": "dashboard",
        },
    )

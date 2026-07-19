"""下载服务：分享链接校验、流式下载、计数"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import DownloadLog, PackageFile, ShareLink, Version
from app.services.share_link_service import is_expired, is_over_quota
from app.utils.platform import file_path


async def get_link_with_file(db: AsyncSession, token: str) -> tuple[ShareLink, PackageFile] | None:
    """加载分享链接及其关联的文件。
    - package_file_id 模式：直接返回该文件
    - version_id 模式：返回该版本下的第一个文件（访客可在页面选平台，这里作为默认）
    """
    result = await db.execute(
        select(ShareLink).where(ShareLink.token == token)
    )
    link = result.scalar_one_or_none()
    if link is None:
        return None

    if link.package_file_id:
        pf_result = await db.execute(
            select(PackageFile)
            .where(PackageFile.id == link.package_file_id)
        )
        pf = pf_result.scalar_one_or_none()
        if pf is None:
            return None
        return link, pf

    if link.version_id:
        ver_result = await db.execute(
            select(Version)
            .where(Version.id == link.version_id)
        )
        ver = ver_result.scalar_one_or_none()
        if ver is None:
            return None
        files_result = await db.execute(
            select(PackageFile)
            .where(PackageFile.version_id == ver.id)
            .order_by(PackageFile.id)
        )
        files = files_result.scalars().all()
        if not files:
            return None
        return link, files[0]

    return None


def link_status(link: ShareLink) -> str:
    """返回链接状态：ok / expired / over_quota / file_missing"""
    if is_expired(link):
        return "expired"
    if is_over_quota(link):
        return "over_quota"
    return "ok"


def is_verified(request: Request, link: ShareLink) -> bool:
    """检查访客是否已通过密码验证（Cookie 标记）"""
    if link.password_hash is None:
        return True
    cookie_name = f"{settings.VERIFIED_COOKIE_PREFIX}{link.id}"
    signed = request.cookies.get(cookie_name)
    if not signed:
        return False
    from app.security import verify_cookie_value

    value = verify_cookie_value(signed, max_age=settings.VERIFIED_COOKIE_TTL_SECONDS)
    return value == str(link.id)


def set_verified_cookie(response, link: ShareLink) -> None:
    """写入验证通过的 Cookie"""
    from app.security import sign_cookie_value

    cookie_name = f"{settings.VERIFIED_COOKIE_PREFIX}{link.id}"
    response.set_cookie(
        key=cookie_name,
        value=sign_cookie_value(str(link.id)),
        httponly=True,
        samesite="lax",
        max_age=settings.VERIFIED_COOKIE_TTL_SECONDS,
        path="/",
    )


async def stream_file(
    db: AsyncSession,
    link: ShareLink,
    pf: PackageFile,
    request: Request,
) -> StreamingResponse:
    """流式返回文件，并增加下载计数 + 写日志"""
    platform_code = pf.platform.code if pf.platform else "unknown"
    abs_path = file_path(platform_code, pf.stored_filename)
    if not abs_path.exists():
        # 文件丢失，写失败日志
        await _log_download(db, link.id, pf.id, request, success=False)
        return HTMLResponse("<h1>文件不可用</h1><p>资源已被删除</p>", status_code=410)

    # 计数 +1（不放在事务里，避免长下载阻塞 DB）
    link.download_count += 1
    pf.download_count += 1
    await db.commit()
    await _log_download(db, link.id, pf.id, request, success=True)

    async def file_iterator():
        try:
            with abs_path.open("rb") as f:
                while chunk := f.read(settings.DOWNLOAD_CHUNK_SIZE):
                    yield chunk
        except Exception:
            # 下载中断不回滚计数（已开始下载视为成功）
            pass

    return StreamingResponse(
        file_iterator(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{pf.original_filename}"',
            "Content-Length": str(pf.file_size),
        },
    )


async def _log_download(
    db: AsyncSession,
    link_id: int | None,
    file_id: int | None,
    request: Request,
    success: bool,
) -> None:
    try:
        log = DownloadLog(
            share_link_id=link_id,
            package_file_id=file_id,
            ip=_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:1000],
            success=success,
        )
        db.add(log)
        await db.commit()
    except Exception:
        # 日志失败不影响下载
        await db.rollback()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

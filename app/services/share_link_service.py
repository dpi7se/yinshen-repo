"""分享链接服务：生成 token、校验密码/有效期/次数"""
from __future__ import annotations

from datetime import datetime, timezone

from nanoid import generate as nanoid_generate
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ShareLink
from app.security import hash_password, verify_password


def generate_token() -> str:
    """生成 21 字符 nanoid（URL 安全）"""
    return nanoid_generate(size=21)


async def create_public_link_for_file(
    db: AsyncSession,
    package_file_id: int,
    created_by: int,
) -> ShareLink:
    """为文件创建公开链接（无密码、永久、无限次）"""
    link = ShareLink(
        token=generate_token(),
        package_file_id=package_file_id,
        version_id=None,
        password_hash=None,
        expires_at=None,
        max_downloads=None,
        download_count=0,
        is_public=True,
        label="公开链接",
        created_by=created_by,
    )
    db.add(link)
    await db.flush()
    return link


async def create_link(
    db: AsyncSession,
    *,
    package_file_id: int | None = None,
    version_id: int | None = None,
    password: str | None = None,
    expires_at: datetime | None = None,
    max_downloads: int | None = None,
    label: str = "",
    created_by: int,
) -> ShareLink:
    """创建分享链接（应用层强制 package_file_id/version_id 二选一）"""
    if (package_file_id is None) == (version_id is None):
        raise ValueError("package_file_id 和 version_id 必须二选一")

    link = ShareLink(
        token=generate_token(),
        package_file_id=package_file_id,
        version_id=version_id,
        password_hash=hash_password(password) if password else None,
        expires_at=expires_at,
        max_downloads=max_downloads,
        download_count=0,
        is_public=False,
        label=label,
        created_by=created_by,
    )
    db.add(link)
    await db.flush()
    return link


def is_expired(link: ShareLink) -> bool:
    if link.expires_at is None:
        return False
    return datetime.now(timezone.utc) > link.expires_at


def is_over_quota(link: ShareLink) -> bool:
    if link.max_downloads is None:
        return False
    return link.download_count >= link.max_downloads


def verify_link_password(link: ShareLink, password: str) -> bool:
    if link.password_hash is None:
        return True
    return verify_password(password, link.password_hash)

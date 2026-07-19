"""上传服务：文件归位、哈希计算、平台校验"""
from __future__ import annotations

import hashlib

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import PackageFile, Platform
from app.utils.platform import file_path, get_extension, is_extension_allowed
from app.utils.storage import generate_stored_filename


async def save_upload_to_platform(
    upload: UploadFile,
    platform: Platform,
    chunk_size: int = 1024 * 1024,  # 1MB 写盘分块
) -> tuple[str, int, str]:
    """将上传文件保存到对应平台目录，返回 (stored_filename, size, sha256)
    - 不写数据库，只落盘
    - 流式分块写盘，避免内存爆炸
    """
    ext = get_extension(upload.filename or "")
    if not is_extension_allowed(upload.filename or "", platform):
        allowed = ", ".join(platform.allowed_extensions)
        raise ValueError(f"扩展名 .{ext} 不被 {platform.name} 平台接受（允许：{allowed}）")

    stored_filename = generate_stored_filename(upload.filename or "file")
    target = file_path(platform.code, stored_filename)
    target.parent.mkdir(parents=True, exist_ok=True)

    size = 0
    sha = hashlib.sha256()
    with target.open("wb") as f:
        while True:
            chunk = await upload.read(chunk_size)
            if not chunk:
                break
            size += len(chunk)
            if size > settings.MAX_UPLOAD_SIZE_BYTES:
                f.close()
                target.unlink(missing_ok=True)
                raise ValueError(
                    f"文件大小超过上限 {settings.MAX_UPLOAD_SIZE_MB} MB"
                )
            sha.update(chunk)
            f.write(chunk)

    return stored_filename, size, sha.hexdigest()


async def create_package_file_record(
    db: AsyncSession,
    version_id: int,
    platform_id: int,
    original_filename: str,
    stored_filename: str,
    file_size: int,
    file_hash: str,
    arch: str | None = None,
    system_tags: list | None = None,
) -> PackageFile:
    """创建文件记录"""
    pf = PackageFile(
        version_id=version_id,
        platform_id=platform_id,
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_size=file_size,
        file_hash=file_hash,
        arch=arch,
        system_tags=system_tags or [],
        download_count=0,
    )
    db.add(pf)
    await db.flush()
    return pf


def delete_package_file_from_disk(platform_code: str, stored_filename: str) -> None:
    target = file_path(platform_code, stored_filename)
    target.unlink(missing_ok=True)

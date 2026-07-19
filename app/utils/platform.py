"""平台相关工具：扩展名校验、路径计算"""
from pathlib import Path

from app.config import settings
from app.models import Platform


def get_extension(filename: str) -> str:
    """获取文件扩展名（小写）。tar.gz 等双扩展名特殊处理"""
    lower = filename.lower()
    for special in ("tar.gz", "tar.bz2", "tar.xz"):
        if lower.endswith("." + special):
            return special
    return Path(filename).suffix.lstrip(".").lower()


def is_extension_allowed(filename: str, platform: Platform) -> bool:
    ext = get_extension(filename)
    allowed = [e.lower() for e in platform.allowed_extensions]
    return ext in allowed


def platform_dir(code: str) -> Path:
    return settings.FILES_DIR / code


def file_path(code: str, stored_filename: str) -> Path:
    return platform_dir(code) / stored_filename

"""存储工具：UUID 文件名、图标路径"""
import uuid
from pathlib import Path

from app.config import settings

ALLOWED_ICON_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "svg", "gif"}


def generate_stored_filename(original: str) -> str:
    """生成 UUID 前缀的存储文件名，保留原扩展名"""
    suffix = Path(original).suffix
    return f"{uuid.uuid4().hex}{suffix}"


def icon_dir(software_id: int) -> Path:
    return settings.ICONS_DIR / str(software_id)


def icon_relative_path(software_id: int, stored_filename: str) -> str:
    """返回相对路径用于数据库存储与 URL"""
    return f"/static/icons/{software_id}/{stored_filename}"


def icon_abs_path(software_id: int, stored_filename: str) -> Path:
    return icon_dir(software_id) / stored_filename


def is_icon_extension_allowed(filename: str) -> bool:
    ext = Path(filename).suffix.lstrip(".").lower()
    return ext in ALLOWED_ICON_EXTENSIONS

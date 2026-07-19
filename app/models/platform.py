"""平台字典模型"""
from sqlalchemy import JSON, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Platform(Base):
    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(50))
    icon: Mapped[str] = mapped_column(String(50), default="")
    allowed_extensions: Mapped[list] = mapped_column(JSON, default=list)


# 平台预设数据，启动时初始化
PLATFORM_SEED = [
    {"code": "windows", "name": "Windows", "icon": "windows", "allowed_extensions": ["exe", "msi", "zip"]},
    {"code": "macos", "name": "macOS", "icon": "apple", "allowed_extensions": ["dmg", "pkg", "zip"]},
    {"code": "ios", "name": "iOS", "icon": "mobile", "allowed_extensions": ["ipa"]},
    {"code": "android", "name": "Android", "icon": "android", "allowed_extensions": ["apk", "apks", "xapk"]},
    {"code": "linux", "name": "Linux", "icon": "linux", "allowed_extensions": ["AppImage", "deb", "rpm", "tar.gz", "sh"]},
]

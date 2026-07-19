"""安装包文件模型"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base


class PackageFile(Base):
    __tablename__ = "package_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("versions.id", ondelete="CASCADE"), index=True
    )
    platform_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("platforms.id"), index=True
    )
    original_filename: Mapped[str] = mapped_column(String(500))
    stored_filename: Mapped[str] = mapped_column(String(500))
    file_size: Mapped[int] = mapped_column(BigInteger)
    file_hash: Mapped[str] = mapped_column(String(64), default="")
    arch: Mapped[str | None] = mapped_column(String(20), nullable=True)
    system_tags: Mapped[list] = mapped_column(JSON, default=list)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    version: Mapped[Version] = relationship("Version", back_populates="files")
    platform: Mapped[Platform] = relationship("Platform")


# 文件末尾导入避免循环依赖；因 from __future__ import annotations，注解延迟评估
from app.models.platform import Platform  # noqa: E402
from app.models.version import Version  # noqa: E402

"""分享链接模型"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ShareLink(Base):
    __tablename__ = "share_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    # 二选一约束由应用层校验
    package_file_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("package_files.id", ondelete="CASCADE"), nullable=True, index=True
    )
    version_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("versions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    max_downloads: Mapped[int | None] = mapped_column(Integer, nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    is_public: Mapped[bool] = mapped_column(default=False)  # 公开链接（商店下载按钮用）
    label: Mapped[str] = mapped_column(String(100), default="")  # 备注
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    package_file: Mapped[PackageFile | None] = relationship("PackageFile")
    version: Mapped[Version | None] = relationship("Version")


# 文件末尾导入避免循环依赖；因 from __future__ import annotations，注解延迟评估
from app.models.package_file import PackageFile  # noqa: E402
from app.models.version import Version  # noqa: E402

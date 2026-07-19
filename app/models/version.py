"""软件版本模型"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Version(Base):
    __tablename__ = "versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    software_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("softwares.id", ondelete="CASCADE"), index=True
    )
    version_string: Mapped[str] = mapped_column(String(100))
    release_notes: Mapped[str] = mapped_column(Text, default="")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    software: Mapped[Software] = relationship("Software", back_populates="versions")
    files: Mapped[list[PackageFile]] = relationship(
        "PackageFile", back_populates="version", cascade="all, delete-orphan"
    )


# 文件末尾导入避免循环依赖；因 from __future__ import annotations，注解延迟评估
from app.models.package_file import PackageFile  # noqa: E402
from app.models.software import Software  # noqa: E402

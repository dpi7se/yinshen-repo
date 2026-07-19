"""首次启动引导：创建超级管理员 + 初始化平台字典"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import PLATFORM_SEED, Platform, User
from app.security import hash_password


async def bootstrap(db: AsyncSession) -> None:
    """启动时执行：
    1. 若无用户，用 ADMIN_BOOTSTRAP_* 创建一个 super_admin
    2. 若无平台，初始化 5 个平台记录
    """
    await _bootstrap_admin(db)
    await _bootstrap_platforms(db)
    await db.commit()


async def _bootstrap_admin(db: AsyncSession) -> None:
    result = await db.execute(select(User).limit(1))
    if result.scalar_one_or_none() is not None:
        return
    admin = User(
        username=settings.ADMIN_BOOTSTRAP_USERNAME,
        password_hash=hash_password(settings.ADMIN_BOOTSTRAP_PASSWORD),
        role="super_admin",
        must_change_password=True,
    )
    db.add(admin)


async def _bootstrap_platforms(db: AsyncSession) -> None:
    result = await db.execute(select(Platform).limit(1))
    if result.scalar_one_or_none() is not None:
        return
    for seed in PLATFORM_SEED:
        db.add(Platform(**seed))

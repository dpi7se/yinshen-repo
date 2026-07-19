"""数据库引擎与会话管理"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


class Base(DeclarativeBase):
    """所有 ORM 模型的基类"""


engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    # SQLite WAL 模式，提升并发
    connect_args={"check_same_thread": False},
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖：注入数据库会话"""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """启动时初始化数据库 schema + 启用 WAL + 写入 PRAGMA"""
    # PRAGMA 必须在事务外执行（SQLite 限制）
    async with engine.connect() as conn:
        await conn.exec_driver_sql("PRAGMA journal_mode=WAL;")
        await conn.exec_driver_sql("PRAGMA synchronous=NORMAL;")
        await conn.exec_driver_sql("PRAGMA foreign_keys=ON;")
    # 创建所有表（在事务内）
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

"""隐神软仓 - FastAPI 应用入口"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.database import async_session_factory, init_db
from app.routers import router_registry
from app.services.bootstrap_service import bootstrap


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动：确保目录、密钥、数据库、首次引导
    settings.ensure_directories()
    settings.ensure_secret_key()
    await init_db()
    async with async_session_factory() as db:
        await bootstrap(db)
    yield


app = FastAPI(
    title="隐神软仓",
    description="自托管软件安装包分发商店",
    version="0.1.0",
    lifespan=lifespan,
)

# 静态资源
# 注意：更具体的 /static/icons 必须先注册，否则会被 /static 前缀抢先匹配。
# icons 目录在 /data/icons（容器内），由 lifespan 的 ensure_directories() 创建，
# 此处使用 check_dir=False 避免导入期目录不存在导致报错。
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

app.mount("/static/icons", StaticFiles(directory=settings.ICONS_DIR, check_dir=False), name="icons")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 模板
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.state.templates = templates

# 路由注册
for r in router_registry:
    app.include_router(r)


# 健康检查
@app.get("/healthz")
async def healthz():
    return JSONResponse({"status": "ok"})


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):
    return templates.TemplateResponse(
        "public/error.html",
        {"request": request, "code": 404, "message": "页面不存在"},
        status_code=404,
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    return templates.TemplateResponse(
        "public/error.html",
        {"request": request, "code": 500, "message": "服务器内部错误"},
        status_code=500,
    )

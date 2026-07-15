"""
FastAPI 应用主入口
配置中间件、生命周期事件、路由注册
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_app_settings
from app.core.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化数据库，关闭时释放连接池"""
    app_settings = get_app_settings()
    if app_settings.DEBUG:
        await init_db()  # 开发模式自动建表（生产环境使用 Alembic）
    yield
    await close_db()


def create_app() -> FastAPI:
    """工厂函数：创建并配置 FastAPI 应用实例"""
    app_settings = get_app_settings()

    app = FastAPI(
        title=app_settings.APP_NAME,
        version=app_settings.APP_VERSION,
        description="数字孪生智能运维平台 API",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    from app.api.v1 import devices, telemetry, chat, alerts
    from app.api.v1.router import api_v1_router

    app.include_router(api_v1_router, prefix="/api/v1")

    # 健康检查端点
    @app.get("/health", tags=["系统"])
    async def health_check():
        return {"status": "ok", "version": app_settings.APP_VERSION}

    return app


app = create_app()

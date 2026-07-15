"""
应用配置管理
使用 pydantic-settings 从环境变量 / .env 文件加载配置
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# 项目根目录（digital-twin/）
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_ROOT = Path(__file__).resolve().parent.parent


class AppSettings(BaseSettings):
    """应用基本配置"""

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    # 应用信息
    APP_NAME: str = "Digital Twin Platform"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS 配置（前端开发时使用 localhost）
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000", "http://localhost:8501"]


class DatabaseSettings(BaseSettings):
    """PostgreSQL 数据库配置"""

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    # 数据库连接信息
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "digital_twin"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"

    # 连接池配置
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30

    @property
    def async_database_url(self) -> str:
        """异步连接 URL（asyncpg）"""
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def sync_database_url(self) -> str:
        """同步连接 URL（Alembic 迁移使用）"""
        return (
            f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )


class DeepSeekSettings(BaseSettings):
    """DeepSeek API 配置"""

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # 对话压缩配置
    MAX_CONTEXT_TOKENS: int = 4000          # 上下文最大 token 数
    SLIDING_WINDOW_SIZE: int = 10           # 滑动窗口保留最近 N 轮对话
    ENABLE_SUMMARY_COMPRESSION: bool = True # 是否启用摘要压缩


class AlertSettings(BaseSettings):
    """告警系统配置"""

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    # 告警检测间隔（秒）
    ALERT_CHECK_INTERVAL: int = 30

    # 网络搜索 API（告警历史未命中时使用）
    TAVILY_API_KEY: str = ""
    SEARCH_API_PROVIDER: str = "tavily"  # tavily | serpapi


@lru_cache
def get_app_settings() -> AppSettings:
    return AppSettings()


@lru_cache
def get_db_settings() -> DatabaseSettings:
    return DatabaseSettings()


@lru_cache
def get_deepseek_settings() -> DeepSeekSettings:
    return DeepSeekSettings()


@lru_cache
def get_alert_settings() -> AlertSettings:
    return AlertSettings()

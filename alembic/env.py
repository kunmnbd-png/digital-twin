"""
Alembic 迁移环境配置
"""

import sys
from pathlib import Path

# 将 backend 目录加入 sys.path，使模型可被导入
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# 导入所有模型，确保 Base.metadata 包含所有表定义
from app.core.database import Base
from app.models import *  # noqa: F401, F403

# Alembic Config 对象
config = context.config

# 日志配置
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 目标 metadata（用于自动生成迁移脚本）
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式：生成 SQL 脚本，无需数据库连接"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式：连接数据库执行迁移"""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

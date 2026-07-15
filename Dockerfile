FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖（asyncpg 编译需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# 复制依赖文件并安装
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]"

# 复制应用代码
COPY backend/ ./backend/

# 设置 Python 路径
ENV PYTHONPATH=/app/backend

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ===== 暗黑科技购物商城 - Docker 生产环境镜像 =====
#
# 使用轻量级 Python 镜像作为基础，减小镜像体积
# 多阶段构建优化：仅安装生产必需依赖

# 基础镜像：Python 3.12 slim 版本（体积小、安全性高）
FROM python:3.12-slim

# 设置元数据标签
LABEL maintainer="NEXUS MALL Team"
LABEL description="暗黑科技购物商城 - 生产环境镜像"
LABEL version="1.0.0"

# 设置环境变量
# PYTHONDONTWRITEBYTECODE=1：禁止 Python 写入 .pyc 字节码文件（容器内不需要）
# PYTHONUNBUFFERED=1：禁用 Python 输出缓冲，确保日志实时输出到容器日志
# PORT：服务端口，默认 8000，云平台可通过环境变量覆盖
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# 设置工作目录为 /app
WORKDIR /app

# 先单独复制依赖文件，利用 Docker 层缓存机制
# 只有当 requirements.txt 变化时才会重新安装依赖
COPY requirements.txt .

# 安装 Python 依赖
# --no-cache-dir：不缓存 pip 下载包，减小镜像体积
# --upgrade pip：确保 pip 为最新版本
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 复制整个项目到工作目录
COPY . .

# 暴露服务端口（声明性，实际端口由运行时决定）
EXPOSE ${PORT}

# 健康检查：每 30 秒检查一次 /health 接口
# 确保云平台能正确判断容器是否存活
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT}/health')" || exit 1

# 启动命令：使用 Uvicorn 运行 FastAPI 应用
# --host 0.0.0.0：监听所有网络接口（容器内必须）
# --port $PORT：使用环境变量指定的端口
# --workers 1：单工作进程（SQLite 不支持多进程并发写入）
# --proxy-headers：信任反向代理的 X-Forwarded-* 头
# --forwarded-allow-ips '*'：允许所有来源的转发头
CMD ["sh", "-c", "uvicorn backend.app:app --host 0.0.0.0 --port ${PORT} --workers 1 --proxy-headers --forwarded-allow-ips '*'"]
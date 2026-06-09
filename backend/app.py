"""
===== FastAPI 主应用入口 =====

本模块是商城后端的核心入口文件，负责：
1. 创建 FastAPI 应用实例并配置元数据
2. 挂载静态文件服务（前端资源）
3. 注册所有 API 路由
4. 配置 CORS 中间件（支持跨域请求）
5. 应用启动时自动初始化数据库
6. 启动定时任务调度器（自动刷新优惠商品）
"""

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

# 将项目根目录加入 Python 路径，确保模块导入正常
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.database import init_database
from backend.routes import router
from backend.scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理器
    
    在应用启动时执行初始化操作：
    1. 初始化数据库（创建表、插入种子数据）
    2. 启动定时任务调度器
    
    在应用关闭时执行清理操作
    """
    # ===== 启动阶段 =====
    print("=" * 50)
    print("🚀 购物商城服务启动中...")
    print("=" * 50)
    
    # 初始化数据库
    print("[启动] 初始化数据库...")
    await init_database()
    print("[启动] 数据库初始化完成 ✓")
    
    # 启动定时任务调度器
    print("[启动] 启动定时任务调度器...")
    start_scheduler()
    print("[启动] 定时任务调度器已启动 ✓")
    
    print("=" * 50)
    print("✅ 购物商城服务启动成功！")
    print("=" * 50)
    
    yield  # 应用运行期间
    
    # ===== 关闭阶段 =====
    print("[关闭] 购物商城服务正在关闭...")


# ===== 创建 FastAPI 应用实例 =====
app = FastAPI(
    title="🛒 暗黑科技购物商城",
    description="一个充满科技感的现代线上购物商城 API",
    version="1.0.0",
    lifespan=lifespan  # 绑定生命周期管理器
)

# ===== 配置 CORS 中间件 =====
# 允许前端页面跨域调用 API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # 允许所有来源（生产环境应限制）
    allow_credentials=True,        # 允许携带凭证
    allow_methods=["*"],           # 允许所有 HTTP 方法
    allow_headers=["*"],           # 允许所有请求头
)

# ===== 注册 API 路由 =====
app.include_router(router)

# ===== 挂载静态文件目录 =====
# 获取前端静态文件的绝对路径
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


# ===== 首页路由 =====
@app.get("/")
async def serve_index():
    """
    提供前端首页
    
    当用户访问根路径时，返回 index.html 页面
    这是单页应用（SPA）的标准做法
    """
    index_path = os.path.join(frontend_dir, "index.html")
    return FileResponse(index_path, media_type="text/html")


@app.get("/favicon.ico")
async def favicon():
    """
    提供网站图标
    
    避免浏览器请求 favicon.ico 时返回 404 错误
    """
    return {"message": "No favicon"}


# ===== 健康检查接口 =====
@app.get("/health")
async def health_check():
    """
    服务健康检查接口
    
    用于监控系统或负载均衡器检测服务是否正常运行
    云平台（如 Render）会定期调用此接口确认服务存活
    """
    return {"status": "healthy", "service": "shopping_mall"}

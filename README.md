# 🛒 NEXUS MALL - 暗黑科技购物商城

一个充满未来科技感的现代线上购物商城，采用前后端分离架构。

## 🚀 技术栈

- **后端**: Python FastAPI + aiosqlite (异步) + APScheduler (定时任务)
- **前端**: HTML5 + Tailwind CSS (CDN) + 模块化原生 JavaScript
- **数据库**: SQLite (零配置，开箱即用)

## 📁 项目结构

```
shopping_mall/
├── backend/                 # 后端 Python 应用
│   ├── app.py              # FastAPI 主入口
│   ├── database.py         # 异步数据库模块
│   ├── schemas.py          # Pydantic 数据模型
│   ├── routes.py           # RESTful API 路由
│   └── scheduler.py        # 定时任务调度器
├── frontend/                # 前端静态资源
│   ├── index.html          # 主页面
│   ├── css/style.css       # 自定义样式
│   └── js/                 # JavaScript 模块
│       ├── api.js          # API 通信层
│       ├── cart.js         # 购物车模块
│       ├── products.js     # 商品模块
│       └── app.js          # 应用主模块
├── Dockerfile              # Docker 部署配置
├── render.yaml             # Render 云平台配置
├── requirements.txt        # Python 依赖
└── .gitignore              # Git 忽略文件
```

## 🏃 本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动服务器
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload

# 3. 打开浏览器访问
# http://127.0.0.1:8000
```

## 🌐 部署到公网

详见下方部署教程，推荐使用 Render 免费部署。

## 📡 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/products` | 获取商品列表 |
| GET | `/api/products/{id}` | 获取商品详情 |
| GET | `/api/products/featured/list` | 精选推荐 |
| GET | `/api/categories` | 获取分类列表 |
| GET | `/api/cart` | 获取购物车 |
| POST | `/api/cart/add` | 添加到购物车 |
| PUT | `/api/cart/{id}` | 更新购物车项 |
| DELETE | `/api/cart/{id}` | 删除购物车项 |
| POST | `/api/orders` | 创建订单 |
| GET | `/api/orders` | 获取订单列表 |
| GET | `/health` | 健康检查 |
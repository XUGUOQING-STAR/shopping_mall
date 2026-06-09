"""
===== 数据库初始化与连接管理模块 =====

本模块负责：
1. 使用 aiosqlite 实现异步数据库操作
2. 初始化数据库表结构（商品表、购物车表、订单表）
3. 提供数据库连接的上下文管理器
4. 插入初始种子数据，确保商城有商品可展示
"""

import aiosqlite
import os
from datetime import datetime
from contextlib import asynccontextmanager

# 数据库文件路径 - 优先使用环境变量（生产环境），否则使用项目根目录
# 在云平台部署时，可通过 DATABASE_PATH 环境变量指向持久化存储卷
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(os.path.dirname(os.path.dirname(__file__)), "shopping_mall.db"))


@asynccontextmanager
async def get_db():
    """
    获取数据库连接的异步上下文管理器
    
    使用方式：
        async with get_db() as db:
            await db.execute("SELECT * FROM products")
    
    Returns:
        aiosqlite.Connection: 异步数据库连接对象
    """
    # 创建异步数据库连接
    db = await aiosqlite.connect(DB_PATH)
    # 启用外键约束，确保数据完整性
    await db.execute("PRAGMA foreign_keys = ON")
    # 设置行工厂，使查询结果可以像字典一样访问
    db.row_factory = aiosqlite.Row
    try:
        yield db
        # 如果没有异常，提交事务
        await db.commit()
    except Exception:
        # 发生异常时回滚事务
        await db.rollback()
        raise
    finally:
        # 无论如何都关闭连接
        await db.close()


async def init_database():
    """
    初始化数据库表结构和种子数据
    
    创建三张核心表：
    1. products - 商品表：存储商品信息，包括名称、价格、图片、分类等
    2. cart_items - 购物车表：存储用户购物车中的商品及数量
    3. orders - 订单表：存储订单信息
    4. order_items - 订单明细表：存储订单中的具体商品
    
    同时插入初始商品数据，确保商城首次运行时有内容展示
    """
    async with aiosqlite.connect(DB_PATH) as db:
        # ===== 创建商品表 =====
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- 商品唯一ID，自增主键
                name TEXT NOT NULL,                      -- 商品名称，不允许为空
                description TEXT,                        -- 商品描述
                price REAL NOT NULL,                     -- 商品价格，浮点数
                original_price REAL,                     -- 原价（用于显示折扣）
                image_url TEXT,                          -- 商品图片URL
                category TEXT NOT NULL DEFAULT '数码',   -- 商品分类
                stock INTEGER NOT NULL DEFAULT 100,      -- 库存数量
                is_featured BOOLEAN DEFAULT 0,           -- 是否为精选推荐商品
                is_on_sale BOOLEAN DEFAULT 0,            -- 是否正在促销
                rating REAL DEFAULT 4.5,                 -- 商品评分（1-5）
                sales_count INTEGER DEFAULT 0,           -- 已售数量
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- 创建时间
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP   -- 更新时间
            )
        """)

        # ===== 创建购物车表 =====
        await db.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- 购物车记录ID
                product_id INTEGER NOT NULL,             -- 关联的商品ID
                quantity INTEGER NOT NULL DEFAULT 1,     -- 商品数量，默认1
                session_id TEXT NOT NULL DEFAULT 'default',  -- 会话ID（区分不同用户）
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE  -- 外键关联商品表
            )
        """)

        # ===== 创建订单表 =====
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- 订单ID
                order_number TEXT NOT NULL UNIQUE,       -- 订单编号（人类可读）
                total_amount REAL NOT NULL,              -- 订单总金额
                status TEXT NOT NULL DEFAULT 'pending',  -- 订单状态：pending/paid/shipped/completed
                session_id TEXT NOT NULL DEFAULT 'default',
                shipping_address TEXT,                   -- 收货地址
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ===== 创建订单明细表 =====
        await db.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,  -- 明细ID
                order_id INTEGER NOT NULL,               -- 关联的订单ID
                product_id INTEGER NOT NULL,             -- 关联的商品ID
                product_name TEXT NOT NULL,              -- 冗余存储商品名称（快照）
                product_price REAL NOT NULL,             -- 冗余存储商品价格（快照）
                quantity INTEGER NOT NULL,               -- 购买数量
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        # ===== 检查是否需要插入种子数据 =====
        cursor = await db.execute("SELECT COUNT(*) FROM products")
        row = await cursor.fetchone()
        count = row[0] if row else 0

        if count == 0:
            # 如果商品表为空，插入初始种子数据
            await _insert_seed_data(db)

        # 提交所有更改
        await db.commit()
        print("[数据库] 初始化完成，所有表已创建")


async def _insert_seed_data(db):
    """
    插入商品种子数据
    
    包含多分类的科技感商品，每个商品都精心设计了名称、描述、价格和分类信息
    这些数据确保商城首次运行时有丰富的商品内容展示
    
    Args:
        db: 数据库连接对象
    """
    # 定义种子商品数据 - 覆盖多个热门分类
    products = [
        # ===== 数码科技分类 =====
        ("量子计算笔记本 Pro X", "搭载第四代量子处理器，128GB量子内存，1TB光子存储，重新定义计算极限", 
         15999.0, 19999.0, "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400", "数码", 50, 1, 1, 4.9, 2341),
        
        ("全息投影智能手表 Ultra", "支持全息交互界面，健康监测升级版，72小时超长续航，IPX9级防水",
         3299.0, 4299.0, "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400", "数码", 200, 1, 1, 4.8, 5621),
        
        ("神经链接无线耳机 Elite", "脑机接口技术，主动降噪4.0，空间音频全景声，触觉反馈系统",
         1899.0, 2499.0, "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400", "数码", 300, 1, 0, 4.7, 8932),
        
        ("16K超清曲面显示器", "16K分辨率，Mini-LED背光，240Hz刷新率，1ms响应时间，专业色彩校准",
         8999.0, 11999.0, "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=400", "数码", 80, 1, 1, 4.9, 1567),
        
        ("AI机械键盘 Master", "自适应触感轴体，AI智能背光，手势控制区域，无线充电底座",
         1299.0, 1699.0, "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=400", "数码", 500, 1, 0, 4.6, 3421),
        
        # ===== 智能家居分类 =====
        ("智能全屋中枢 Hub Max", "兼容5000+智能设备，AI场景引擎，语音+手势+眼神三重交互",
         2999.0, 3999.0, "https://images.unsplash.com/photo-1558618666-fcd25c85f82e?w=400", "智能家居", 150, 1, 1, 4.8, 4521),
        
        ("自适应氛围灯光系统", "1600万色智能灯带套装，跟随音乐/视频自动变色，支持分区控制",
         899.0, 1299.0, "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400", "智能家居", 400, 0, 0, 4.5, 6789),
        
        ("智能空气净化器 Eco", "HEPA 14级过滤，负离子发生器，PM2.5实时监测，APP远程控制",
         2499.0, 3299.0, "https://images.unsplash.com/photo-1585771724684-38269d6639fd?w=400", "智能家居", 200, 1, 0, 4.7, 3245),
        
        ("智能安防摄像头 360°", "4K超清画质，AI人形侦测，双向语音，红外夜视，云/本地双存储",
         699.0, 999.0, "https://images.unsplash.com/photo-1558002038-1055907df827?w=400", "智能家居", 300, 0, 1, 4.6, 7890),
        
        ("智能门锁 Titan Pro", "3D人脸识别+指纹+密码+NFC四重解锁，C级锁芯，防撬报警",
         1999.0, 2799.0, "https://images.unsplash.com/photo-1558618666-fcd25c85f82e?w=400", "智能家居", 100, 1, 1, 4.8, 2345),
        
        # ===== 穿戴设备分类 =====
        ("AR智能眼镜 Vision Pro", "Micro-OLED显示，手势+眼动追踪，8小时续航，轻量化钛合金框架",
         8999.0, 12999.0, "https://images.unsplash.com/photo-1572569511254-d8f925fe2cbb?w=400", "穿戴设备", 50, 1, 1, 4.9, 890),
        
        ("智能健康手环 Bio Sense", "血氧/血糖/血压三合一监测，ECG心电图，14天超长续航",
         599.0, 899.0, "https://images.unsplash.com/photo-1575311373937-040b8e1fd5b6?w=400", "穿戴设备", 600, 0, 0, 4.5, 12345),
        
        ("骨传导运动耳机 Sport", "开放式音频设计，32GB内置存储，IP68防水，心率监测",
         799.0, 1099.0, "https://images.unsplash.com/photo-1590658268037-6bf12f032f55?w=400", "穿戴设备", 400, 0, 1, 4.6, 6789),
        
        ("智能戒指 Aura", "NFC支付/门禁，健康追踪，手势控制，7天续航，钛金属材质",
         1299.0, 1799.0, "https://images.unsplash.com/photo-1605100804763-247f67b3557e?w=400", "穿戴设备", 200, 1, 0, 4.4, 2341),
        
        # ===== 游戏娱乐分类 =====
        ("次世代游戏主机 Nova X", "定制GPU 20TFLOPS，2TB NVMe SSD，向下兼容4代游戏",
         4999.0, 5999.0, "https://images.unsplash.com/photo-1606144042614-b2417e99c4e3?w=400", "游戏娱乐", 100, 1, 1, 4.9, 4567),
        
        ("VR游戏头盔 Infinity", "4K×4K双眼分辨率，120Hz刷新率，6DoF追踪，无线串流",
         5999.0, 7999.0, "https://images.unsplash.com/photo-1622979135225-d2ba269cf1ac?w=400", "游戏娱乐", 80, 1, 0, 4.8, 1890),
        
        ("RGB电竞椅 Throne", "人体工学设计，4D扶手，180°可躺，内置音响，RGB灯效",
         2999.0, 3999.0, "https://images.unsplash.com/photo-1592078615290-033ee584e267?w=400", "游戏娱乐", 150, 0, 1, 4.7, 3456),
        
        ("游戏手柄 Elite Controller", "可更换摇杆模块，背键映射，扳机锁，蓝牙5.3+有线双模",
         499.0, 699.0, "https://images.unsplash.com/photo-1592840496694-26d035b52b48?w=400", "游戏娱乐", 500, 0, 0, 4.5, 8901),
        
        # ===== 摄影器材分类 =====
        ("全画幅微单相机 Alpha 9", "6100万像素，8K视频录制，AI对焦系统，5轴防抖，双卡槽",
         29999.0, 35999.0, "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=400", "摄影器材", 30, 1, 1, 4.9, 567),
        
        ("电影镜头套装 Cine Prime", "T1.5大光圈，11片光圈叶片，防尘防滴，专业电影级光学",
         12999.0, 16999.0, "https://images.unsplash.com/photo-1617005082133-548c4dd27f35?w=400", "摄影器材", 50, 1, 0, 4.8, 234),
        
        ("无人机航拍 Explorer Max", "8K摄像，46分钟续航，全向避障，15km图传，智能跟随4.0",
         7999.0, 9999.0, "https://images.unsplash.com/photo-1473968512647-3e447244af8f?w=400", "摄影器材", 80, 1, 1, 4.7, 1234),
        
        ("便携稳定器 Gimbal Pro", "3轴电机稳定，AI追踪，内置补光灯，16小时续航，折叠设计",
         1599.0, 2199.0, "https://images.unsplash.com/photo-1585399000684-d2f72660f092?w=400", "摄影器材", 200, 0, 0, 4.6, 3456),
        
        # ===== 生活电器分类 =====
        ("智能咖啡机 Barista", "一键萃取，自动打奶泡，APP定制配方，豆/粉双用，自动清洗",
         3999.0, 5299.0, "https://images.unsplash.com/photo-1517668808822-9ebb02f2a0e6?w=400", "生活电器", 100, 1, 1, 4.8, 2345),
        
        ("扫拖机器人 Master S10", "LiDAR导航，5000Pa大吸力，自动集尘/洗拖布/补水，AI避障",
         3499.0, 4499.0, "https://images.unsplash.com/photo-1558618666-fcd25c85f82e?w=400", "生活电器", 150, 1, 0, 4.7, 5678),
        
        ("空气炸锅 Turbo Chef", "6L大容量，360°热风循环，12种预设菜单，触控面板，可拆洗",
         599.0, 899.0, "https://images.unsplash.com/photo-1585515320310-259814833e62?w=400", "生活电器", 400, 0, 1, 4.5, 9012),
    ]

    # 使用 executemany 批量插入所有商品数据
    await db.executemany("""
        INSERT INTO products (name, description, price, original_price, image_url, category, stock, is_featured, is_on_sale, rating, sales_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, products)

    print(f"[种子数据] 已插入 {len(products)} 个商品")
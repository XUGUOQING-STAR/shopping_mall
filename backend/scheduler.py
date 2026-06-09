"""
===== 定时任务调度器模块 =====

本模块实现了自动刷新优惠商品的功能：
1. 使用 APScheduler 创建定时任务调度器
2. 每隔一定时间自动模拟更新商品的促销状态
3. 随机选择部分商品设置为促销状态
4. 更新商品价格和评分等动态数据

这模拟了真实电商平台的运营场景：
- 商品的促销活动会定期更新
- 热门商品的销量和评分会实时变化
- 新的优惠活动会不断推出
"""

import random
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from backend.database import get_db

# 创建异步调度器实例
scheduler = AsyncIOScheduler()


async def refresh_sale_items():
    """
    刷新促销商品任务
    
    定时执行的操作：
    1. 随机选择 5-10 个商品标记为促销状态
    2. 为促销商品生成折扣价格（8-95折）
    3. 更新部分商品的销量和评分（模拟实时变化）
    4. 记录操作日志
    
    这个任务模拟了真实电商平台的运营动态，让用户感受到商城的"活跃度"
    """
    try:
        print(f"\n[定时任务] 🔄 开始刷新促销商品 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        async with get_db() as db:
            # ===== 步骤1：重置所有商品的促销状态 =====
            await db.execute("UPDATE products SET is_on_sale = 0")
            
            # ===== 步骤2：随机选择商品设置为促销 =====
            # 查询所有商品ID
            cursor = await db.execute("SELECT id, price FROM products")
            all_products = await cursor.fetchall()
            
            if not all_products:
                print("[定时任务] ⚠️ 商品表为空，跳过刷新")
                return
            
            # 随机选择 5-10 个商品作为促销商品
            sale_count = random.randint(5, min(10, len(all_products)))
            sale_products = random.sample(all_products, sale_count)
            
            # 为每个促销商品设置折扣
            for product in sale_products:
                # 生成 80%-95% 的折扣率
                discount = random.uniform(0.80, 0.95)
                # 计算促销价格（保留两位小数）
                sale_price = round(product["price"] * discount, 2)
                
                # 更新商品为促销状态
                await db.execute("""
                    UPDATE products 
                    SET is_on_sale = 1, 
                        original_price = price,
                        price = ?
                    WHERE id = ?
                """, (sale_price, product["id"]))
            
            # ===== 步骤3：随机更新部分商品的销量和评分 =====
            # 模拟商品热度的实时变化
            update_count = random.randint(3, 8)
            update_products = random.sample(all_products, min(update_count, len(all_products)))
            
            for product in update_products:
                # 销量增加 1-50
                sales_increment = random.randint(1, 50)
                # 评分微调 (-0.1 到 +0.1)
                rating_change = random.uniform(-0.1, 0.1)
                
                await db.execute("""
                    UPDATE products 
                    SET sales_count = sales_count + ?,
                        rating = MIN(5.0, MAX(1.0, rating + ?))
                    WHERE id = ?
                """, (sales_increment, rating_change, product["id"]))
            
            await db.commit()
            
            # ===== 步骤4：输出操作日志 =====
            print(f"[定时任务] ✅ 成功刷新 {sale_count} 个促销商品")
            print(f"[定时任务] 📊 已更新 {update_count} 个商品的销量和评分")
            
            # 展示促销商品列表
            cursor = await db.execute("""
                SELECT name, price, original_price 
                FROM products 
                WHERE is_on_sale = 1 
                LIMIT 5
            """)
            sale_items = await cursor.fetchall()
            
            if sale_items:
                print("[定时任务] 🏷️ 当前促销商品（部分）：")
                for item in sale_items:
                    discount_rate = round((item["price"] / item["original_price"]) * 100, 1)
                    print(f"  - {item['name']}: ¥{item['price']} (原价 ¥{item['original_price']}, {discount_rate}折)")
    
    except Exception as e:
        # 捕获并记录异常，避免定时任务因异常而停止
        print(f"[定时任务] ❌ 刷新促销商品失败: {e}")


async def add_new_product():
    """
    模拟上新商品任务（可选功能）
    
    随机生成一个新商品并添加到数据库
    模拟电商平台持续上新的运营策略
    """
    try:
        # 新商品模板库
        new_product_templates = [
            ("智能翻译耳机 Lingua", "支持128种语言实时翻译，AI降噪，同声传译模式", "穿戴设备"),
            ("透明电视 Clear View", "55寸透明OLED屏幕，AI场景融合，手势控制", "智能家居"),
            ("飞行汽车模型 SkyRider", "1:10比例精密模型，可遥控飞行，LED灯光系统", "游戏娱乐"),
            ("脑机接口头环 NeuroLink", "意念控制设备，专注力训练，睡眠监测", "穿戴设备"),
            ("全息投影仪 HoloBeam", "空中触控交互，4K全息影像，商务/娱乐双模式", "数码"),
            ("AI画板 ArtBot", "AI辅助绘画，实时风格迁移，压感手写笔", "数码"),
            ("太阳能充电背包 SolarPack", "28W太阳能板，USB-C快充，防水面料", "穿戴设备"),
            ("智能种植舱 GreenPod", "自动浇水/补光/温控，APP远程管理，室内园艺", "智能家居"),
        ]
        
        # 随机选择一个模板
        template = random.choice(new_product_templates)
        
        # 生成随机价格 (999-19999)
        price = round(random.uniform(999, 19999), 2)
        # 原价比现价高 10%-30%
        original_price = round(price * random.uniform(1.1, 1.3), 2)
        
        async with get_db() as db:
            # 检查是否已有同名商品（避免重复）
            cursor = await db.execute("SELECT COUNT(*) FROM products WHERE name = ?", (template[0],))
            count = (await cursor.fetchone())[0]
            
            if count == 0:
                # 插入新商品
                await db.execute("""
                    INSERT INTO products (name, description, price, original_price, image_url, category, stock, is_featured, is_on_sale, rating, sales_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    template[0], template[1], price, original_price,
                    f"https://images.unsplash.com/photo-1518770660439-4636190af475?w=400",
                    template[2], random.randint(10, 100), 1, 0,
                    round(random.uniform(4.0, 5.0), 1), 0
                ))
                await db.commit()
                print(f"[定时任务] 🆕 新商品上架：{template[0]}")
            else:
                print(f"[定时任务] ℹ️ 商品「{template[0]}」已存在，跳过上架")
    
    except Exception as e:
        print(f"[定时任务] ❌ 上新商品失败: {e}")


def start_scheduler():
    """
    启动定时任务调度器
    
    配置并启动两个定时任务：
    1. 促销刷新任务：每 2 分钟执行一次，更新促销商品和价格
    2. 商品上新任务：每 5 分钟执行一次，模拟新商品上架
    
    使用 AsyncIOScheduler 支持异步任务执行
    """
    # 添加促销刷新任务
    scheduler.add_job(
        refresh_sale_items,
        trigger=IntervalTrigger(minutes=2),  # 每2分钟执行
        id="refresh_sales",                   # 任务唯一ID
        name="刷新促销商品",                    # 任务名称（便于日志识别）
        replace_existing=True                  # 如果同ID任务已存在，替换它
    )
    
    # 添加商品上新任务
    scheduler.add_job(
        add_new_product,
        trigger=IntervalTrigger(minutes=5),  # 每5分钟执行
        id="add_new_product",
        name="模拟商品上新",
        replace_existing=True
    )
    
    # 启动调度器
    scheduler.start()
    print("[调度器] ✅ 定时任务已启动：")
    print("  - 促销刷新：每 2 分钟")
    print("  - 商品上新：每 5 分钟")
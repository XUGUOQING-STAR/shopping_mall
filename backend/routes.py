"""
===== API 路由模块 =====

本模块定义了商城的所有 RESTful API 接口：

商品相关：
- GET /api/products - 获取商品列表（支持分类筛选、搜索、排序）
- GET /api/products/{id} - 获取单个商品详情
- GET /api/products/featured/list - 获取精选推荐商品
- GET /api/categories - 获取所有商品分类

购物车相关：
- GET /api/cart - 获取购物车内容
- POST /api/cart/add - 添加商品到购物车
- PUT /api/cart/{id} - 更新购物车商品数量
- DELETE /api/cart/{id} - 从购物车删除商品
- DELETE /api/cart - 清空购物车

订单相关：
- POST /api/orders - 创建订单（从购物车结算）
- GET /api/orders - 获取订单列表
- GET /api/orders/{id} - 获取订单详情
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime
import uuid

from backend.database import get_db
from backend.schemas import (
    ProductResponse, CartItemAdd, CartItemUpdate,
    CartItemResponse, CartResponse, OrderCreate,
    OrderResponse, OrderListResponse, MessageResponse,
    CategoryResponse
)

# 创建路由器实例，所有路由将以 /api 为前缀
router = APIRouter(prefix="/api")


# ==================== 商品相关接口 ====================

@router.get("/products", response_model=List[ProductResponse])
async def get_products(
    category: Optional[str] = Query(None, description="按分类筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    sort_by: Optional[str] = Query("newest", description="排序方式：newest/price_asc/price_desc/sales/rating"),
    is_featured: Optional[bool] = Query(None, description="是否只显示精选商品"),
    is_on_sale: Optional[bool] = Query(None, description="是否只显示促销商品"),
    limit: int = Query(50, description="返回数量限制", ge=1, le=100),
    offset: int = Query(0, description="偏移量（分页用）", ge=0)
):
    """
    获取商品列表接口
    
    支持多种筛选和排序方式，满足不同场景的商品展示需求：
    - 首页展示：不传参数，获取全部商品
    - 分类页：传入 category 参数
    - 搜索结果：传入 search 参数
    - 促销专区：传入 is_on_sale=true
    
    Args:
        category: 商品分类名称
        search: 搜索关键词（匹配商品名称和描述）
        sort_by: 排序字段
        is_featured: 筛选精选商品
        is_on_sale: 筛选促销商品
        limit: 返回数量上限
        offset: 分页偏移量
    
    Returns:
        List[ProductResponse]: 商品列表
    """
    # 构建 SQL 查询语句
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    
    # 应用分类筛选
    if category and category != "全部":
        query += " AND category = ?"
        params.append(category)
    
    # 应用搜索筛选（模糊匹配名称和描述）
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern])
    
    # 应用精选筛选
    if is_featured is not None:
        query += " AND is_featured = ?"
        params.append(1 if is_featured else 0)
    
    # 应用促销筛选
    if is_on_sale is not None:
        query += " AND is_on_sale = ?"
        params.append(1 if is_on_sale else 0)
    
    # 应用排序
    sort_mapping = {
        "newest": "created_at DESC",
        "price_asc": "price ASC",
        "price_desc": "price DESC",
        "sales": "sales_count DESC",
        "rating": "rating DESC",
        "default": "id ASC"
    }
    order_by = sort_mapping.get(sort_by, "created_at DESC")
    query += f" ORDER BY {order_by}"
    
    # 应用分页
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    # 执行查询
    async with get_db() as db:
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
    
    # 将数据库行转换为响应模型
    products = []
    for row in rows:
        product = ProductResponse(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            price=row["price"],
            original_price=row["original_price"],
            image_url=row["image_url"],
            category=row["category"],
            stock=row["stock"],
            is_featured=bool(row["is_featured"]),
            is_on_sale=bool(row["is_on_sale"]),
            rating=row["rating"],
            sales_count=row["sales_count"],
            created_at=str(row["created_at"]) if row["created_at"] else None,
            updated_at=str(row["updated_at"]) if row["updated_at"] else None
        )
        products.append(product)
    
    return products


@router.get("/products/featured/list", response_model=List[ProductResponse])
async def get_featured_products(limit: int = Query(8, description="返回数量")):
    """
    获取精选推荐商品
    
    返回标记为精选的商品，用于首页推荐区域展示
    通常按销量和评分综合排序，展示最优质的商品
    
    Args:
        limit: 返回数量限制
    
    Returns:
        List[ProductResponse]: 精选商品列表
    """
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT * FROM products 
               WHERE is_featured = 1 
               ORDER BY sales_count DESC, rating DESC 
               LIMIT ?""",
            (limit,)
        )
        rows = await cursor.fetchall()
    
    return [
        ProductResponse(
            id=row["id"], name=row["name"], description=row["description"],
            price=row["price"], original_price=row["original_price"],
            image_url=row["image_url"], category=row["category"],
            stock=row["stock"], is_featured=bool(row["is_featured"]),
            is_on_sale=bool(row["is_on_sale"]), rating=row["rating"],
            sales_count=row["sales_count"],
            created_at=str(row["created_at"]) if row["created_at"] else None,
            updated_at=str(row["updated_at"]) if row["updated_at"] else None
        )
        for row in rows
    ]


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int):
    """
    获取单个商品详情
    
    根据商品ID查询完整的商品信息，用于商品详情页展示
    
    Args:
        product_id: 商品ID
    
    Returns:
        ProductResponse: 商品详细信息
    
    Raises:
        HTTPException 404: 商品不存在
    """
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = await cursor.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="商品不存在")
    
    return ProductResponse(
        id=row["id"], name=row["name"], description=row["description"],
        price=row["price"], original_price=row["original_price"],
        image_url=row["image_url"], category=row["category"],
        stock=row["stock"], is_featured=bool(row["is_featured"]),
        is_on_sale=bool(row["is_on_sale"]), rating=row["rating"],
        sales_count=row["sales_count"],
        created_at=str(row["created_at"]) if row["created_at"] else None,
        updated_at=str(row["updated_at"]) if row["updated_at"] else None
    )


@router.get("/categories", response_model=List[CategoryResponse])
async def get_categories():
    """
    获取所有商品分类及各分类商品数量
    
    用于前端导航栏和分类筛选功能
    
    Returns:
        List[CategoryResponse]: 分类列表，包含分类名和商品数量
    """
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT category, COUNT(*) as count 
               FROM products 
               GROUP BY category 
               ORDER BY count DESC"""
        )
        rows = await cursor.fetchall()
    
    # 添加"全部"分类，数量为所有商品总数
    total_cursor = await db.execute("SELECT COUNT(*) FROM products") if not rows else None
    
    categories = [CategoryResponse(name="全部", count=sum(r["count"] for r in rows))]
    for row in rows:
        categories.append(CategoryResponse(name=row["category"], count=row["count"]))
    
    return categories


# ==================== 购物车相关接口 ====================

@router.get("/cart", response_model=CartResponse)
async def get_cart(session_id: str = Query(default="default", description="会话ID")):
    """
    获取购物车内容
    
    查询指定会话的所有购物车项，并关联商品信息进行展示
    计算每项的小计和购物车总金额
    
    Args:
        session_id: 会话标识符，用于区分不同用户的购物车
    
    Returns:
        CartResponse: 购物车完整信息，包含商品列表和汇总数据
    """
    async with get_db() as db:
        # 联表查询购物车项和商品信息
        cursor = await db.execute("""
            SELECT ci.id, ci.product_id, ci.quantity,
                   p.name as product_name, p.price as product_price,
                   p.image_url as product_image
            FROM cart_items ci
            JOIN products p ON ci.product_id = p.id
            WHERE ci.session_id = ?
            ORDER BY ci.created_at DESC
        """, (session_id,))
        rows = await cursor.fetchall()
    
    # 构建购物车响应数据
    items = []
    total_amount = 0.0
    total_items = 0
    
    for row in rows:
        subtotal = row["product_price"] * row["quantity"]  # 计算小计
        total_amount += subtotal  # 累加总金额
        total_items += row["quantity"]  # 累加总件数
        
        items.append(CartItemResponse(
            id=row["id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            product_price=row["product_price"],
            product_image=row["product_image"],
            quantity=row["quantity"],
            subtotal=subtotal
        ))
    
    return CartResponse(
        items=items,
        total_amount=round(total_amount, 2),  # 保留两位小数
        total_items=total_items
    )


@router.post("/cart/add", response_model=MessageResponse)
async def add_to_cart(item: CartItemAdd, session_id: str = Query(default="default")):
    """
    添加商品到购物车
    
    如果购物车中已存在相同商品，则增加数量；
    如果是新商品，则创建新的购物车记录。
    添加前会检查商品库存是否充足。
    
    Args:
        item: 包含商品ID和数量的请求体
        session_id: 会话标识符
    
    Returns:
        MessageResponse: 操作结果消息
    
    Raises:
        HTTPException 404: 商品不存在
        HTTPException 400: 库存不足
    """
    async with get_db() as db:
        # 首先检查商品是否存在且有库存
        cursor = await db.execute("SELECT * FROM products WHERE id = ?", (item.product_id,))
        product = await cursor.fetchone()
        
        if not product:
            raise HTTPException(status_code=404, detail="商品不存在")
        
        if product["stock"] < item.quantity:
            raise HTTPException(status_code=400, detail=f"库存不足，当前库存：{product['stock']}")
        
        # 检查购物车中是否已有该商品
        cursor = await db.execute(
            "SELECT * FROM cart_items WHERE product_id = ? AND session_id = ?",
            (item.product_id, session_id)
        )
        existing = await cursor.fetchone()
        
        if existing:
            # 如果已存在，更新数量（累加）
            new_quantity = existing["quantity"] + item.quantity
            if new_quantity > product["stock"]:
                raise HTTPException(status_code=400, detail="超出库存限制")
            await db.execute(
                "UPDATE cart_items SET quantity = ? WHERE id = ?",
                (new_quantity, existing["id"])
            )
        else:
            # 如果不存在，插入新的购物车记录
            await db.execute(
                "INSERT INTO cart_items (product_id, quantity, session_id) VALUES (?, ?, ?)",
                (item.product_id, item.quantity, session_id)
            )
        
        await db.commit()
    
    return MessageResponse(message="已添加到购物车", success=True)


@router.put("/cart/{item_id}", response_model=MessageResponse)
async def update_cart_item(item_id: int, item: CartItemUpdate, session_id: str = Query(default="default")):
    """
    更新购物车商品数量
    
    直接设置购物车中某个商品的数量（非增量操作）
    数量为0时自动删除该购物车项
    
    Args:
        item_id: 购物车记录ID
        item: 包含新数量的请求体
        session_id: 会话标识符
    
    Returns:
        MessageResponse: 操作结果消息
    
    Raises:
        HTTPException 404: 购物车项不存在
    """
    async with get_db() as db:
        # 验证购物车项存在且属于当前会话
        cursor = await db.execute(
            "SELECT ci.*, p.stock FROM cart_items ci JOIN products p ON ci.product_id = p.id WHERE ci.id = ? AND ci.session_id = ?",
            (item_id, session_id)
        )
        cart_item = await cursor.fetchone()
        
        if not cart_item:
            raise HTTPException(status_code=404, detail="购物车项不存在")
        
        # 检查库存
        if item.quantity > cart_item["stock"]:
            raise HTTPException(status_code=400, detail="超出库存限制")
        
        if item.quantity <= 0:
            # 数量为0或负数时删除该项
            await db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
        else:
            # 更新数量
            await db.execute(
                "UPDATE cart_items SET quantity = ? WHERE id = ?",
                (item.quantity, item_id)
            )
        
        await db.commit()
    
    return MessageResponse(message="购物车已更新", success=True)


@router.delete("/cart/{item_id}", response_model=MessageResponse)
async def remove_from_cart(item_id: int, session_id: str = Query(default="default")):
    """
    从购物车删除指定商品
    
    根据购物车记录ID删除单个商品项
    
    Args:
        item_id: 购物车记录ID
        session_id: 会话标识符
    
    Returns:
        MessageResponse: 操作结果消息
    
    Raises:
        HTTPException 404: 购物车项不存在
    """
    async with get_db() as db:
        # 验证购物车项存在
        cursor = await db.execute(
            "SELECT * FROM cart_items WHERE id = ? AND session_id = ?",
            (item_id, session_id)
        )
        if not await cursor.fetchone():
            raise HTTPException(status_code=404, detail="购物车项不存在")
        
        # 执行删除
        await db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
        await db.commit()
    
    return MessageResponse(message="已从购物车移除", success=True)


@router.delete("/cart", response_model=MessageResponse)
async def clear_cart(session_id: str = Query(default="default")):
    """
    清空购物车
    
    删除指定会话的所有购物车记录
    通常在订单创建成功后调用
    
    Args:
        session_id: 会话标识符
    
    Returns:
        MessageResponse: 操作结果消息
    """
    async with get_db() as db:
        await db.execute("DELETE FROM cart_items WHERE session_id = ?", (session_id,))
        await db.commit()
    
    return MessageResponse(message="购物车已清空", success=True)


# ==================== 订单相关接口 ====================

@router.post("/orders", response_model=OrderResponse)
async def create_order(order_data: OrderCreate, session_id: str = Query(default="default")):
    """
    创建订单（从购物车结算）
    
    执行完整的订单创建流程：
    1. 验证购物车非空
    2. 检查所有商品库存
    3. 创建订单主记录
    4. 创建订单明细记录（快照商品信息）
    5. 扣减商品库存
    6. 清空购物车
    
    这是一个事务性操作，任何步骤失败都会回滚
    
    Args:
        order_data: 订单信息（收货地址等）
        session_id: 会话标识符
    
    Returns:
        OrderResponse: 创建成功的订单详情
    
    Raises:
        HTTPException 400: 购物车为空或库存不足
    """
    async with get_db() as db:
        # 步骤1：获取购物车内容
        cursor = await db.execute("""
            SELECT ci.*, p.name as product_name, p.price as product_price, p.stock
            FROM cart_items ci
            JOIN products p ON ci.product_id = p.id
            WHERE ci.session_id = ?
        """, (session_id,))
        cart_items = await cursor.fetchall()
        
        if not cart_items:
            raise HTTPException(status_code=400, detail="购物车为空，无法创建订单")
        
        # 步骤2：验证库存充足
        for item in cart_items:
            if item["stock"] < item["quantity"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"商品「{item['product_name']}」库存不足，当前库存：{item['stock']}"
                )
        
        # 步骤3：计算订单总金额
        total_amount = sum(item["product_price"] * item["quantity"] for item in cart_items)
        total_amount = round(total_amount, 2)
        
        # 步骤4：生成唯一订单编号（格式：ORD-年月日时分秒-4位随机数）
        order_number = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
        
        # 步骤5：创建订单主记录
        cursor = await db.execute("""
            INSERT INTO orders (order_number, total_amount, status, session_id, shipping_address)
            VALUES (?, ?, 'pending', ?, ?)
        """, (order_number, total_amount, session_id, order_data.shipping_address))
        order_id = cursor.lastrowid
        
        # 步骤6：创建订单明细并扣减库存
        for item in cart_items:
            # 插入订单明细（快照商品信息，不受后续商品信息变更影响）
            await db.execute("""
                INSERT INTO order_items (order_id, product_id, product_name, product_price, quantity)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, item["product_id"], item["product_name"], item["product_price"], item["quantity"]))
            
            # 扣减商品库存
            await db.execute("""
                UPDATE products SET stock = stock - ?, sales_count = sales_count + ?
                WHERE id = ?
            """, (item["quantity"], item["quantity"], item["product_id"]))
        
        # 步骤7：清空购物车
        await db.execute("DELETE FROM cart_items WHERE session_id = ?", (session_id,))
        
        # 提交事务
        await db.commit()
        
        # 步骤8：构建响应数据
        order_items_response = [
            {
                "id": 0,
                "product_id": item["product_id"],
                "product_name": item["product_name"],
                "product_price": item["product_price"],
                "quantity": item["quantity"]
            }
            for item in cart_items
        ]
        
        return OrderResponse(
            id=order_id,
            order_number=order_number,
            total_amount=total_amount,
            status="pending",
            shipping_address=order_data.shipping_address,
            items=order_items_response,
            created_at=datetime.now().isoformat()
        )


@router.get("/orders", response_model=OrderListResponse)
async def get_orders(session_id: str = Query(default="default")):
    """
    获取订单列表
    
    查询指定会话的所有订单，按创建时间倒序排列
    每个订单都包含其商品明细
    
    Args:
        session_id: 会话标识符
    
    Returns:
        OrderListResponse: 订单列表及总数
    """
    async with get_db() as db:
        # 查询所有订单
        cursor = await db.execute("""
            SELECT * FROM orders WHERE session_id = ? ORDER BY created_at DESC
        """, (session_id,))
        orders = await cursor.fetchall()
        
        result = []
        for order in orders:
            # 查询每个订单的明细
            cursor = await db.execute("""
                SELECT * FROM order_items WHERE order_id = ?
            """, (order["id"],))
            items = await cursor.fetchall()
            
            result.append(OrderResponse(
                id=order["id"],
                order_number=order["order_number"],
                total_amount=order["total_amount"],
                status=order["status"],
                shipping_address=order["shipping_address"],
                items=[
                    {
                        "id": item["id"],
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "product_price": item["product_price"],
                        "quantity": item["quantity"]
                    }
                    for item in items
                ],
                created_at=str(order["created_at"]) if order["created_at"] else None
            ))
    
    return OrderListResponse(orders=result, total_count=len(result))


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: int, session_id: str = Query(default="default")):
    """
    获取单个订单详情
    
    根据订单ID查询完整的订单信息和商品明细
    
    Args:
        order_id: 订单ID
        session_id: 会话标识符
    
    Returns:
        OrderResponse: 订单详细信息
    
    Raises:
        HTTPException 404: 订单不存在
    """
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM orders WHERE id = ? AND session_id = ?",
            (order_id, session_id)
        )
        order = await cursor.fetchone()
        
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")
        
        # 查询订单明细
        cursor = await db.execute(
            "SELECT * FROM order_items WHERE order_id = ?",
            (order_id,)
        )
        items = await cursor.fetchall()
    
    return OrderResponse(
        id=order["id"],
        order_number=order["order_number"],
        total_amount=order["total_amount"],
        status=order["status"],
        shipping_address=order["shipping_address"],
        items=[
            {
                "id": item["id"],
                "product_id": item["product_id"],
                "product_name": item["product_name"],
                "product_price": item["product_price"],
                "quantity": item["quantity"]
            }
            for item in items
        ],
        created_at=str(order["created_at"]) if order["created_at"] else None
    )


@router.get("/stats")
async def get_stats():
    """
    获取商城统计数据
    
    返回商品总数、分类数、促销商品数等统计信息
    用于首页数据展示
    """
    async with get_db() as db:
        # 统计各类数据
        cursor = await db.execute("SELECT COUNT(*) FROM products")
        total_products = (await cursor.fetchone())[0]
        
        cursor = await db.execute("SELECT COUNT(DISTINCT category) FROM products")
        total_categories = (await cursor.fetchone())[0]
        
        cursor = await db.execute("SELECT COUNT(*) FROM products WHERE is_on_sale = 1")
        on_sale_count = (await cursor.fetchone())[0]
        
        cursor = await db.execute("SELECT COUNT(*) FROM orders")
        total_orders = (await cursor.fetchone())[0]
    
    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "on_sale_count": on_sale_count,
        "total_orders": total_orders
    }
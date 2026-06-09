"""
===== Pydantic 数据模型（Schema）模块 =====

本模块定义了所有 API 接口的请求和响应数据结构：
1. 使用 Pydantic v2 的 BaseModel 进行数据验证
2. 提供统一的数据格式规范
3. 支持 JSON 序列化/反序列化
4. 包含详细的字段说明和验证规则
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ===== 商品相关 Schema =====

class ProductBase(BaseModel):
    """
    商品基础信息模型
    
    包含商品的核心属性，用于创建和更新商品时的数据验证
    """
    name: str = Field(..., description="商品名称", min_length=1, max_length=200)
    description: Optional[str] = Field(None, description="商品详细描述")
    price: float = Field(..., description="商品现价", gt=0)
    original_price: Optional[float] = Field(None, description="商品原价（用于显示折扣）")
    image_url: Optional[str] = Field(None, description="商品图片URL地址")
    category: str = Field(default="数码", description="商品分类")
    stock: int = Field(default=100, description="库存数量", ge=0)
    is_featured: bool = Field(default=False, description="是否为精选推荐商品")
    is_on_sale: bool = Field(default=False, description="是否正在促销中")


class ProductResponse(ProductBase):
    """
    商品响应模型
    
    继承基础模型，额外包含数据库生成的字段
    用于 API 返回完整的商品信息
    """
    id: int = Field(..., description="商品唯一标识ID")
    rating: float = Field(default=4.5, description="商品评分（1.0-5.0）")
    sales_count: int = Field(default=0, description="已售出数量")
    created_at: Optional[str] = Field(None, description="商品上架时间")
    updated_at: Optional[str] = Field(None, description="最后更新时间")

    model_config = {"from_attributes": True}


# ===== 购物车相关 Schema =====

class CartItemAdd(BaseModel):
    """
    添加商品到购物车的请求模型
    
    指定要添加的商品ID和数量
    """
    product_id: int = Field(..., description="要添加的商品ID")
    quantity: int = Field(default=1, description="添加数量", ge=1, le=99)


class CartItemUpdate(BaseModel):
    """
    更新购物车商品数量的请求模型
    
    直接设置新的数量值（非增量操作）
    """
    quantity: int = Field(..., description="新的商品数量", ge=1, le=99)


class CartItemResponse(BaseModel):
    """
    购物车项响应模型
    
    包含购物车记录信息及其关联的商品详情
    """
    id: int = Field(..., description="购物车记录ID")
    product_id: int = Field(..., description="关联的商品ID")
    product_name: str = Field(..., description="商品名称")
    product_price: float = Field(..., description="商品单价")
    product_image: Optional[str] = Field(None, description="商品图片URL")
    quantity: int = Field(..., description="购买数量")
    subtotal: float = Field(..., description="小计金额（单价×数量）")


class CartResponse(BaseModel):
    """
    购物车完整响应模型
    
    包含所有购物车项及汇总信息
    """
    items: List[CartItemResponse] = Field(default_factory=list, description="购物车商品列表")
    total_amount: float = Field(default=0.0, description="购物车总金额")
    total_items: int = Field(default=0, description="购物车商品总件数")


# ===== 订单相关 Schema =====

class OrderCreate(BaseModel):
    """
    创建订单的请求模型
    
    包含收货地址等订单必要信息
    购物车内容将从数据库读取
    """
    shipping_address: Optional[str] = Field(None, description="收货地址")
    session_id: str = Field(default="default", description="会话ID")


class OrderItemResponse(BaseModel):
    """
    订单明细响应模型
    
    展示订单中每个商品的购买信息
    """
    id: int = Field(..., description="明细记录ID")
    product_id: int = Field(..., description="商品ID")
    product_name: str = Field(..., description="商品名称（下单时快照）")
    product_price: float = Field(..., description="商品单价（下单时快照）")
    quantity: int = Field(..., description="购买数量")


class OrderResponse(BaseModel):
    """
    订单完整响应模型
    
    包含订单基本信息和所有商品明细
    """
    id: int = Field(..., description="订单ID")
    order_number: str = Field(..., description="订单编号")
    total_amount: float = Field(..., description="订单总金额")
    status: str = Field(..., description="订单状态")
    shipping_address: Optional[str] = Field(None, description="收货地址")
    items: List[OrderItemResponse] = Field(default_factory=list, description="订单商品列表")
    created_at: Optional[str] = Field(None, description="下单时间")


class OrderListResponse(BaseModel):
    """
    订单列表响应模型
    
    用于分页展示用户的订单历史
    """
    orders: List[OrderResponse] = Field(default_factory=list, description="订单列表")
    total_count: int = Field(default=0, description="订单总数")


# ===== 通用响应 Schema =====

class MessageResponse(BaseModel):
    """
    通用消息响应模型
    
    用于返回操作结果的简单消息
    """
    message: str = Field(..., description="响应消息内容")
    success: bool = Field(default=True, description="操作是否成功")


class CategoryResponse(BaseModel):
    """
    商品分类响应模型
    
    包含分类名称和该分类下的商品数量
    """
    name: str = Field(..., description="分类名称")
    count: int = Field(default=0, description="该分类下的商品数量")
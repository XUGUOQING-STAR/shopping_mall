/**
 * ===== API 通信模块 =====
 * 
 * 本模块封装了所有与后端的 HTTP 通信逻辑：
 * 1. 提供统一的请求方法（GET/POST/PUT/DELETE）
 * 2. 自动处理 JSON 序列化和反序列化
 * 3. 统一的错误处理和超时控制
 * 4. 商品、购物车、订单三类 API 的具体调用方法
 * 
 * 所有方法返回 Promise，支持 async/await 调用方式
 */

// API 基础地址（与当前页面同源）
const API_BASE = '/api';

/**
 * 通用 HTTP 请求方法
 * 
 * 封装了 fetch API，提供统一的错误处理和超时机制
 * 所有其他 API 方法都基于此方法发起请求
 * 
 * @param {string} url - 请求路径（相对于 API_BASE）
 * @param {Object} options - 请求配置项
 * @param {string} options.method - HTTP 方法（GET/POST/PUT/DELETE）
 * @param {Object} options.body - 请求体数据（会自动序列化为 JSON）
 * @param {number} options.timeout - 超时时间（毫秒），默认 10000
 * @returns {Promise<any>} 解析后的响应数据
 * @throws {Error} 网络错误或服务器错误
 */
async function apiRequest(url, options = {}) {
    const { method = 'GET', body, timeout = 10000 } = options;
    
    // 创建 AbortController 用于超时控制
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeout);
    
    try {
        // 构建请求配置
        const fetchOptions = {
            method,
            headers: {
                'Content-Type': 'application/json',
            },
            signal: controller.signal,
        };
        
        // 如果有请求体，序列化为 JSON
        if (body) {
            fetchOptions.body = JSON.stringify(body);
        }
        
        // 发起请求
        const response = await fetch(`${API_BASE}${url}`, fetchOptions);
        
        // 清除超时计时器
        clearTimeout(timeoutId);
        
        // 检查响应状态
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `请求失败: ${response.status}`);
        }
        
        // 解析并返回 JSON 数据
        return await response.json();
    } catch (error) {
        clearTimeout(timeoutId);
        
        // 区分超时错误和其他错误
        if (error.name === 'AbortError') {
            throw new Error('请求超时，请检查网络连接');
        }
        throw error;
    }
}


// ==================== 商品相关 API ====================

/**
 * 商品 API 对象
 * 
 * 包含所有商品相关的接口调用方法
 */
const productApi = {
    /**
     * 获取商品列表
     * 
     * 支持多种筛选和排序参数，用于首页展示、分类筛选、搜索等场景
     * 
     * @param {Object} params - 查询参数
     * @param {string} params.category - 商品分类（"全部"或具体分类名）
     * @param {string} params.search - 搜索关键词
     * @param {string} params.sort_by - 排序方式（newest/price_asc/price_desc/sales/rating）
     * @param {boolean} params.is_featured - 是否只返回精选商品
     * @param {boolean} params.is_on_sale - 是否只返回促销商品
     * @param {number} params.limit - 返回数量限制
     * @returns {Promise<Array>} 商品数组
     */
    async getProducts(params = {}) {
        // 构建查询字符串，过滤掉 undefined 和 null 值
        const queryParams = new URLSearchParams();
        Object.entries(params).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== '') {
                queryParams.append(key, value);
            }
        });
        
        const queryString = queryParams.toString();
        const url = `/products${queryString ? '?' + queryString : ''}`;
        
        return await apiRequest(url);
    },
    
    /**
     * 获取精选推荐商品
     * 
     * 返回标记为精选的商品，用于首页推荐区域
     * 
     * @param {number} limit - 返回数量，默认 8
     * @returns {Promise<Array>} 精选商品数组
     */
    async getFeaturedProducts(limit = 8) {
        return await apiRequest(`/products/featured/list?limit=${limit}`);
    },
    
    /**
     * 获取单个商品详情
     * 
     * 根据商品 ID 获取完整的商品信息
     * 
     * @param {number} productId - 商品 ID
     * @returns {Promise<Object>} 商品详情对象
     */
    async getProduct(productId) {
        return await apiRequest(`/products/${productId}`);
    },
    
    /**
     * 获取所有商品分类
     * 
     * 返回分类列表及各分类的商品数量
     * 
     * @returns {Promise<Array>} 分类数组
     */
    async getCategories() {
        return await apiRequest('/categories');
    },
    
    /**
     * 获取商城统计数据
     * 
     * 返回商品总数、分类数等统计信息
     * 
     * @returns {Promise<Object>} 统计数据对象
     */
    async getStats() {
        return await apiRequest('/stats');
    }
};


// ==================== 购物车相关 API ====================

/**
 * 购物车 API 对象
 * 
 * 包含所有购物车相关的接口调用方法
 * 使用 session_id 区分不同用户的购物车
 */
const cartApi = {
    /**
     * 获取购物车内容
     * 
     * 返回购物车中所有商品及其小计和总金额
     * 
     * @returns {Promise<Object>} 购物车数据（items, total_amount, total_items）
     */
    async getCart() {
        return await apiRequest('/cart');
    },
    
    /**
     * 添加商品到购物车
     * 
     * 如果商品已在购物车中，会累加数量
     * 
     * @param {number} productId - 商品 ID
     * @param {number} quantity - 添加数量，默认 1
     * @returns {Promise<Object>} 操作结果消息
     */
    async addToCart(productId, quantity = 1) {
        return await apiRequest('/cart/add', {
            method: 'POST',
            body: { product_id: productId, quantity }
        });
    },
    
    /**
     * 更新购物车商品数量
     * 
     * 直接设置新的数量值（非增量）
     * 
     * @param {number} itemId - 购物车记录 ID
     * @param {number} quantity - 新的数量
     * @returns {Promise<Object>} 操作结果消息
     */
    async updateCartItem(itemId, quantity) {
        return await apiRequest(`/cart/${itemId}`, {
            method: 'PUT',
            body: { quantity }
        });
    },
    
    /**
     * 从购物车删除商品
     * 
     * @param {number} itemId - 购物车记录 ID
     * @returns {Promise<Object>} 操作结果消息
     */
    async removeFromCart(itemId) {
        return await apiRequest(`/cart/${itemId}`, {
            method: 'DELETE'
        });
    },
    
    /**
     * 清空购物车
     * 
     * 删除当前会话的所有购物车记录
     * 
     * @returns {Promise<Object>} 操作结果消息
     */
    async clearCart() {
        return await apiRequest('/cart', {
            method: 'DELETE'
        });
    }
};


// ==================== 订单相关 API ====================

/**
 * 订单 API 对象
 * 
 * 包含所有订单相关的接口调用方法
 */
const orderApi = {
    /**
     * 创建订单
     * 
     * 从购物车结算，创建新订单
     * 
     * @param {string} shippingAddress - 收货地址
     * @returns {Promise<Object>} 创建成功的订单详情
     */
    async createOrder(shippingAddress = '') {
        return await apiRequest('/orders', {
            method: 'POST',
            body: { shipping_address: shippingAddress }
        });
    },
    
    /**
     * 获取订单列表
     * 
     * 返回当前会话的所有订单
     * 
     * @returns {Promise<Object>} 订单列表数据
     */
    async getOrders() {
        return await apiRequest('/orders');
    },
    
    /**
     * 获取单个订单详情
     * 
     * @param {number} orderId - 订单 ID
     * @returns {Promise<Object>} 订单详情
     */
    async getOrder(orderId) {
        return await apiRequest(`/orders/${orderId}`);
    }
};
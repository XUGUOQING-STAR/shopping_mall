/**
 * ===== 商品展示模块 =====
 * 
 * 本模块负责商品相关的所有前端渲染逻辑：
 * 1. 商品卡片的 HTML 生成（统一模板）
 * 2. 商品网格的批量渲染
 * 3. 评分星星的生成
 * 4. 价格格式化和折扣计算
 * 5. 促销区、精选区、全部商品区的分别渲染
 * 6. 骨架屏加载占位符
 */

/**
 * 生成评分星星的 HTML
 * 
 * 根据评分值（1-5）生成对应数量的实心星和空心星
 * 支持半星显示（>= 0.5 显示实心星）
 * 
 * @param {number} rating - 评分值（1.0-5.0）
 * @returns {string} 星星 HTML 字符串
 */
function renderStars(rating) {
    let html = '<div class="rating-stars">';
    // 遍历 5 颗星
    for (let i = 1; i <= 5; i++) {
        if (i <= Math.floor(rating)) {
            // 满星
            html += '<span class="star">★</span>';
        } else if (i - rating < 1 && i - rating > 0) {
            // 半星（这里用满星近似表示）
            html += '<span class="star">★</span>';
        } else {
            // 空星
            html += '<span class="star empty">★</span>';
        }
    }
    html += `<span class="text-xs text-gray-500 ml-1">${rating.toFixed(1)}</span>`;
    html += '</div>';
    return html;
}

/**
 * 格式化销量数字
 * 
 * 将大数字转换为更易读的格式：
 * - 10000 以上显示为 "x.x万"
 * - 其他数字正常显示
 * 
 * @param {number} count - 销量数字
 * @returns {string} 格式化后的销量文本
 */
function formatSales(count) {
    if (count >= 10000) {
        return (count / 10000).toFixed(1) + '万';
    }
    return count.toLocaleString();
}

/**
 * 计算折扣百分比
 * 
 * 根据现价和原价计算折扣力度，用于显示在促销标签上
 * 
 * @param {number} price - 现价
 * @param {number} originalPrice - 原价
 * @returns {number} 折扣百分比（如 80 表示 8 折）
 */
function getDiscountPercent(price, originalPrice) {
    if (!originalPrice || originalPrice <= price) return 0;
    return Math.round((price / originalPrice) * 100);
}


/**
 * 生成单个商品卡片的 HTML
 * 
 * 这是商品展示的核心模板函数，生成包含以下元素的卡片：
 * - 商品图片（带悬停缩放效果）
 * - 促销/精选标签
 * - 商品名称（截断显示）
 * - 价格信息（现价 + 原价删除线）
 * - 评分和销量
 * - 分类标签
 * - 加入购物车按钮
 * 
 * @param {Object} product - 商品数据对象
 * @returns {string} 商品卡片 HTML 字符串
 */
function renderProductCard(product) {
    // 计算折扣信息
    const discount = getDiscountPercent(product.price, product.original_price);
    
    return `
        <div class="product-card group" onclick="viewProduct(${product.id})">
            <!-- 商品图片区域 -->
            <div class="product-image">
                <img 
                    src="${product.image_url || 'https://via.placeholder.com/400'}" 
                    alt="${product.name}"
                    loading="lazy"
                    onerror="this.src='https://via.placeholder.com/400/1a1a2e/00d4ff?text=NEXUS'"
                >
                
                <!-- 促销折扣标签 -->
                ${product.is_on_sale && discount > 0 ? 
                    `<span class="sale-badge">${discount}折</span>` : ''
                }
                
                <!-- 精选标签 -->
                ${product.is_featured ? 
                    `<span class="featured-badge">✨ 精选</span>` : ''
                }
                
                <!-- 快速添加购物车按钮（图片上悬浮显示） -->
                <div class="absolute bottom-3 left-3 right-3 opacity-0 group-hover:opacity-100 transform translate-y-2 group-hover:translate-y-0 transition-all duration-300 z-10">
                    <button 
                        onclick="addToCart(${product.id}, event)"
                        class="add-to-cart-btn text-xs"
                    >
                        🛒 加入购物车
                    </button>
                </div>
            </div>
            
            <!-- 商品信息区域 -->
            <div class="p-4">
                <!-- 分类标签 -->
                <span class="inline-block px-2 py-0.5 bg-cyber-light/30 text-gray-500 text-[10px] rounded-full mb-2">
                    ${product.category}
                </span>
                
                <!-- 商品名称 -->
                <h4 class="text-sm font-medium text-gray-200 line-clamp-2 mb-2 group-hover:text-neon-blue transition-colors min-h-[2.5rem]">
                    ${product.name}
                </h4>
                
                <!-- 价格区域 -->
                <div class="flex items-baseline gap-2 mb-2">
                    <span class="price-current text-lg">¥${product.price.toFixed(2)}</span>
                    ${product.original_price && product.original_price > product.price ? 
                        `<span class="price-original">¥${product.original_price.toFixed(2)}</span>` : ''
                    }
                </div>
                
                <!-- 评分和销量 -->
                <div class="flex items-center justify-between mb-3">
                    ${renderStars(product.rating)}
                    <span class="text-[10px] text-gray-600">已售 ${formatSales(product.sales_count)}</span>
                </div>
                
                <!-- 库存状态 -->
                <div class="flex items-center justify-between">
                    <span class="text-[10px] ${product.stock > 0 ? 'text-gray-600' : 'text-neon-red'}">
                        ${product.stock > 0 ? `库存 ${product.stock}` : '暂时缺货'}
                    </span>
                    <!-- 手机端可见的加入购物车按钮 -->
                    <button 
                        onclick="addToCart(${product.id}, event)"
                        class="md:hidden px-3 py-1 bg-neon-blue/20 text-neon-blue text-xs rounded-lg hover:bg-neon-blue/30 transition-colors"
                    >
                        加入
                    </button>
                </div>
            </div>
        </div>
    `;
}


/**
 * 生成骨架屏加载占位符
 * 
 * 在数据加载期间显示骨架屏动画，提升用户体验
 * 
 * @param {number} count - 需要生成的骨架屏数量
 * @returns {string} 骨架屏 HTML 字符串
 */
function renderSkeleton(count = 4) {
    let html = '';
    for (let i = 0; i < count; i++) {
        html += `
            <div class="product-card">
                <div class="product-image skeleton" style="aspect-ratio:1"></div>
                <div class="p-4 space-y-3">
                    <div class="skeleton h-3 w-16 rounded"></div>
                    <div class="skeleton h-4 w-full rounded"></div>
                    <div class="skeleton h-4 w-3/4 rounded"></div>
                    <div class="skeleton h-6 w-24 rounded"></div>
                    <div class="skeleton h-8 w-full rounded"></div>
                </div>
            </div>
        `;
    }
    return html;
}


// ===== 区域渲染函数 =====

/**
 * 渲染促销商品区域
 * 
 * 从后端获取正在促销的商品，渲染到促销专区
 * 促销商品以特殊样式展示，带有折扣标签和醒目的价格
 */
async function renderSaleProducts() {
    const container = document.getElementById('sale-products');
    if (!container) return;
    
    // 显示骨架屏加载状态
    container.innerHTML = renderSkeleton(4);
    
    try {
        // 获取促销商品列表
        const products = await productApi.getProducts({ is_on_sale: true, limit: 8 });
        
        if (products.length === 0) {
            container.innerHTML = `
                <div class="col-span-full text-center py-8 text-gray-500">
                    <p>暂无促销商品，请稍后再来 👀</p>
                </div>
            `;
            return;
        }
        
        // 渲染商品卡片
        container.innerHTML = products.map(p => renderProductCard(p)).join('');
    } catch (error) {
        console.error('[商品] 加载促销商品失败:', error);
        container.innerHTML = `
            <div class="col-span-full text-center py-8 text-gray-500">
                <p>加载失败，请刷新重试</p>
            </div>
        `;
    }
}

/**
 * 渲染精选推荐区域
 * 
 * 获取精选商品并渲染到推荐区域
 * 精选商品通常是销量高、评分好的优质商品
 */
async function renderFeaturedProducts() {
    const container = document.getElementById('featured-products');
    if (!container) return;
    
    // 显示骨架屏
    container.innerHTML = renderSkeleton(4);
    
    try {
        const products = await productApi.getFeaturedProducts(8);
        
        if (products.length === 0) {
            container.innerHTML = `
                <div class="col-span-full text-center py-8 text-gray-500">
                    <p>暂无精选商品</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = products.map(p => renderProductCard(p)).join('');
    } catch (error) {
        console.error('[商品] 加载精选商品失败:', error);
        container.innerHTML = `
            <div class="col-span-full text-center py-8 text-gray-500">
                <p>加载失败，请刷新重试</p>
            </div>
        `;
    }
}

/**
 * 渲染全部商品区域
 * 
 * 根据当前选中的分类和排序方式加载商品列表
 * 支持分类筛选、搜索关键词和多种排序方式
 * 
 * @param {Object} params - 筛选和排序参数
 */
async function renderAllProducts(params = {}) {
    const container = document.getElementById('all-products');
    if (!container) return;
    
    // 显示骨架屏
    container.innerHTML = renderSkeleton(8);
    
    try {
        const products = await productApi.getProducts(params);
        
        if (products.length === 0) {
            container.innerHTML = `
                <div class="col-span-full flex flex-col items-center justify-center py-16 text-gray-500">
                    <svg class="w-20 h-20 mb-4 opacity-20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                    </svg>
                    <p class="text-lg mb-1">未找到相关商品</p>
                    <p class="text-sm text-gray-600">试试其他关键词或分类吧</p>
                </div>
            `;
            return;
        }
        
        // 渲染商品卡片，带淡入动画延迟
        container.innerHTML = products.map((p, i) => 
            `<div class="animate-fade-in" style="animation-delay: ${i * 0.05}s">${renderProductCard(p)}</div>`
        ).join('');
    } catch (error) {
        console.error('[商品] 加载商品列表失败:', error);
        container.innerHTML = `
            <div class="col-span-full text-center py-16 text-gray-500">
                <p class="text-lg">加载失败</p>
                <p class="text-sm text-gray-600 mt-1">请检查网络连接后刷新页面</p>
            </div>
        `;
    }
}


/**
 * 查看商品详情
 * 
 * 点击商品卡片时触发，目前简单弹出商品名称
 * 可扩展为商品详情弹窗或跳转详情页
 * 
 * @param {number} productId - 商品 ID
 */
function viewProduct(productId) {
    // 这里可以扩展为打开商品详情弹窗
    // 目前简单实现：不做任何跳转，只触发加入购物车按钮可见
    console.log('[商品] 查看商品详情:', productId);
}
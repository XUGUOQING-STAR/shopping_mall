/**
 * ===== 主应用入口模块 =====
 * 
 * 本模块是前端应用的主控制器，负责：
 * 1. 页面初始化和数据加载
 * 2. 全局状态管理（当前分类、排序方式、搜索关键词）
 * 3. 分类标签的动态生成和切换
 * 4. 搜索功能的处理
 * 5. 排序功能的处理
 * 6. Toast 通知系统
 * 7. 订单弹窗的显示和关闭
 * 8. 滚动动画和粒子背景效果
 */

// ===== 全局状态 =====

/** 当前选中的商品分类 */
let currentCategory = '全部';

/** 当前排序方式 */
let currentSort = 'newest';

/** 当前搜索关键词 */
let currentSearch = '';


// ===== 应用初始化 =====

/**
 * DOM 加载完成后自动执行初始化
 * 
 * 初始化流程：
 * 1. 加载商城统计数据（用于首页数字展示）
 * 2. 加载商品分类标签
 * 3. 加载促销商品
 * 4. 加载精选推荐商品
 * 5. 加载全部商品列表
 * 6. 加载购物车数据
 * 7. 初始化粒子背景效果
 * 8. 初始化滚动监听
 */
document.addEventListener('DOMContentLoaded', async () => {
    console.log('[应用] 🚀 NEXUS MALL 正在初始化...');
    
    // 初始化粒子背景
    initParticles();
    
    // 初始化滚动监听
    initScrollListener();
    
    // 并行加载所有初始数据
    await Promise.all([
        loadStats(),        // 加载统计数据
        loadCategories(),   // 加载分类标签
        loadSaleProducts(), // 加载促销商品
        loadFeaturedProducts(), // 加载精选商品
        loadProducts(),     // 加载全部商品
        loadCart(),         // 加载购物车
    ]);
    
    console.log('[应用] ✅ NEXUS MALL 初始化完成！');
});


// ===== 数据加载函数 =====

/**
 * 加载商城统计数据
 * 
 * 从后端获取商品总数、分类数、促销商品数等
 * 并带动画效果递增显示到首页
 */
async function loadStats() {
    try {
        const stats = await productApi.getStats();
        
        // 带动画效果更新数字
        animateCounter('stat-products', stats.total_products);
        animateCounter('stat-categories', stats.total_categories);
        animateCounter('stat-sale', stats.on_sale_count);
    } catch (error) {
        console.error('[应用] 加载统计数据失败:', error);
    }
}

/**
 * 数字递增动画
 * 
 * 从 0 递增到目标数字，用于首页统计数字的展示
 * 动画时长固定为 1.5 秒
 * 
 * @param {string} elementId - 目标 DOM 元素 ID
 * @param {number} target - 目标数字
 */
function animateCounter(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;
    
    const duration = 1500; // 动画时长（毫秒）
    const steps = 60;      // 动画帧数
    const stepValue = target / steps; // 每帧递增值
    let current = 0;
    let step = 0;
    
    const timer = setInterval(() => {
        step++;
        current = Math.min(Math.round(stepValue * step), target);
        el.textContent = current;
        
        if (step >= steps) {
            clearInterval(timer);
            el.textContent = target; // 确保最终值准确
        }
    }, duration / steps);
}

/**
 * 加载商品分类标签
 * 
 * 从后端获取所有分类，生成分类标签按钮
 * "全部"分类默认选中
 */
async function loadCategories() {
    try {
        const categories = await productApi.getCategories();
        const container = document.getElementById('category-tabs');
        if (!container) return;
        
        // 生成分类标签 HTML
        container.innerHTML = categories.map(cat => `
            <button 
                onclick="selectCategory('${cat.name}')"
                class="category-tab whitespace-nowrap px-4 py-1.5 rounded-full text-sm transition-all duration-300 
                    ${cat.name === currentCategory 
                        ? 'bg-neon-blue text-white shadow-lg shadow-neon-blue/30' 
                        : 'bg-cyber-gray/50 text-gray-400 hover:text-white hover:bg-cyber-gray border border-cyber-light/30'
                    }"
                data-category="${cat.name}"
            >
                ${cat.name}
                <span class="text-xs opacity-60 ml-1">(${cat.count})</span>
            </button>
        `).join('');
    } catch (error) {
        console.error('[应用] 加载分类失败:', error);
    }
}

/**
 * 加载促销商品区域
 * 
 * 调用商品模块的渲染函数
 */
async function loadSaleProducts() {
    await renderSaleProducts();
}

/**
 * 加载精选推荐区域
 * 
 * 调用商品模块的渲染函数
 */
async function loadFeaturedProducts() {
    await renderFeaturedProducts();
}

/**
 * 加载全部商品列表
 * 
 * 根据当前全局状态（分类、排序、搜索）构建查询参数
 * 然后调用商品模块的渲染函数
 */
async function loadProducts() {
    // 构建查询参数
    const params = {
        sort_by: currentSort,
    };
    
    // 添加分类筛选（非"全部"时生效）
    if (currentCategory && currentCategory !== '全部') {
        params.category = currentCategory;
    }
    
    // 添加搜索关键词
    if (currentSearch) {
        params.search = currentSearch;
    }
    
    // 调用商品模块渲染
    await renderAllProducts(params);
}


// ===== 交互处理函数 =====

/**
 * 选择商品分类
 * 
 * 更新当前分类状态，刷新分类标签样式和商品列表
 * 
 * @param {string} category - 分类名称
 */
async function selectCategory(category) {
    currentCategory = category;
    
    // 更新分类标签的激活样式
    document.querySelectorAll('.category-tab').forEach(tab => {
        const isActive = tab.dataset.category === category;
        if (isActive) {
            tab.className = 'category-tab whitespace-nowrap px-4 py-1.5 rounded-full text-sm transition-all duration-300 bg-neon-blue text-white shadow-lg shadow-neon-blue/30';
        } else {
            tab.className = 'category-tab whitespace-nowrap px-4 py-1.5 rounded-full text-sm transition-all duration-300 bg-cyber-gray/50 text-gray-400 hover:text-white hover:bg-cyber-gray border border-cyber-light/30';
        }
    });
    
    // 更新区域标题
    const titleEl = document.getElementById('section-title');
    if (titleEl) {
        titleEl.textContent = category === '全部' ? '📦 全部商品' : `📦 ${category}`;
    }
    
    // 重新加载商品列表
    await loadProducts();
    
    // 平滑滚动到商品区域
    document.getElementById('all-products-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * 处理搜索
 * 
 * 获取搜索输入框的关键词，刷新商品列表
 * 支持按 Enter 键和点击搜索按钮触发
 */
async function handleSearch() {
    const input = document.getElementById('search-input');
    if (!input) return;
    
    currentSearch = input.value.trim();
    
    // 如果搜索关键词为空，恢复全部分类
    if (!currentSearch) {
        currentCategory = '全部';
        await loadCategories(); // 刷新分类标签样式
    }
    
    // 重新加载商品
    await loadProducts();
    
    // 滚动到商品区域
    document.getElementById('all-products-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * 处理排序方式变更
 * 
 * 获取排序选择器的值，刷新商品列表
 */
async function handleSort() {
    const select = document.getElementById('sort-select');
    if (!select) return;
    
    currentSort = select.value;
    await loadProducts();
}


// ===== 订单弹窗 =====

/**
 * 显示订单弹窗
 * 
 * 从后端获取订单列表，渲染到弹窗中
 * 包含订单号、状态、金额、商品明细等信息
 */
async function showOrders() {
    const modal = document.getElementById('orders-modal');
    const list = document.getElementById('orders-list');
    
    if (!modal || !list) return;
    
    // 显示弹窗
    modal.classList.remove('hidden');
    
    // 显示加载状态
    list.innerHTML = `
        <div class="text-center py-8 text-gray-500">
            <div class="animate-spin w-8 h-8 border-2 border-neon-blue border-t-transparent rounded-full mx-auto mb-3"></div>
            <p>加载订单中...</p>
        </div>
    `;
    
    try {
        // 获取订单列表
        const data = await orderApi.getOrders();
        
        if (data.orders.length === 0) {
            list.innerHTML = `
                <div class="text-center py-8 text-gray-500">
                    <svg class="w-16 h-16 mx-auto mb-4 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
                    </svg>
                    <p>暂无订单记录</p>
                    <p class="text-sm text-gray-600 mt-1">快去挑选一些科技好物吧 🚀</p>
                </div>
            `;
            return;
        }
        
        // 渲染订单列表
        list.innerHTML = data.orders.map(order => `
            <div class="bg-cyber-gray/30 border border-cyber-light/20 rounded-xl p-4 animate-fade-in">
                <!-- 订单头部 -->
                <div class="flex items-center justify-between mb-3">
                    <div>
                        <span class="text-xs text-gray-500">订单号</span>
                        <p class="font-orbitron text-sm text-neon-blue">${order.order_number}</p>
                    </div>
                    <span class="px-2 py-0.5 rounded-full text-xs
                        ${order.status === 'pending' ? 'bg-neon-yellow/20 text-neon-yellow' : 'bg-neon-green/20 text-neon-green'}">
                        ${order.status === 'pending' ? '待付款' : order.status}
                    </span>
                </div>
                
                <!-- 订单商品 -->
                <div class="space-y-2 mb-3">
                    ${order.items.map(item => `
                        <div class="flex items-center justify-between text-sm">
                            <span class="text-gray-300 truncate flex-1 mr-2">${item.product_name}</span>
                            <span class="text-gray-500 whitespace-nowrap">×${item.quantity}</span>
                            <span class="text-gray-400 ml-4 whitespace-nowrap">¥${(item.product_price * item.quantity).toFixed(2)}</span>
                        </div>
                    `).join('')}
                </div>
                
                <!-- 订单底部 -->
                <div class="flex items-center justify-between pt-3 border-t border-cyber-light/20">
                    <span class="text-xs text-gray-500">${order.created_at ? new Date(order.created_at).toLocaleString('zh-CN') : ''}</span>
                    <span class="font-orbitron text-lg font-bold text-neon-purple">¥${order.total_amount.toFixed(2)}</span>
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('[订单] 加载失败:', error);
        list.innerHTML = `
            <div class="text-center py-8 text-gray-500">
                <p>加载失败，请重试</p>
            </div>
        `;
    }
}

/**
 * 关闭订单弹窗
 */
function closeOrdersModal() {
    const modal = document.getElementById('orders-modal');
    if (modal) {
        modal.classList.add('hidden');
    }
}


// ===== Toast 通知系统 =====

/**
 * 显示 Toast 通知
 * 
 * 在页面右上角弹出一个临时通知，自动在 3 秒后消失
 * 支持 success、error、info、warning 四种类型
 * 
 * @param {string} message - 通知消息
 * @param {string} type - 通知类型（success/error/info/warning）
 */
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    
    // 根据类型确定颜色配置
    const configs = {
        success: { bg: 'bg-neon-green/20', border: 'border-neon-green/50', text: 'text-neon-green', icon: '✅' },
        error: { bg: 'bg-neon-red/20', border: 'border-neon-red/50', text: 'text-neon-red', icon: '❌' },
        info: { bg: 'bg-neon-blue/20', border: 'border-neon-blue/50', text: 'text-neon-blue', icon: 'ℹ️' },
        warning: { bg: 'bg-neon-yellow/20', border: 'border-neon-yellow/50', text: 'text-neon-yellow', icon: '⚠️' },
    };
    
    const config = configs[type] || configs.info;
    
    // 创建 Toast 元素
    const toast = document.createElement('div');
    toast.className = `flex items-center space-x-3 px-4 py-3 rounded-xl border backdrop-blur-xl ${config.bg} ${config.border} animate-slide-in shadow-lg max-w-sm`;
    toast.innerHTML = `
        <span class="text-lg">${config.icon}</span>
        <p class="text-sm ${config.text}">${message}</p>
    `;
    
    // 添加到容器
    container.appendChild(toast);
    
    // 3 秒后自动移除
    setTimeout(() => {
        toast.style.transform = 'translateX(120%)';
        toast.style.opacity = '0';
        toast.style.transition = 'all 0.3s ease-in';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}


// ===== 视觉效果 =====

/**
 * 初始化粒子背景效果
 * 
 * 使用纯 CSS 创建科技感的浮动粒子
 * 粒子数量为 30 个，随机分布在页面背景上
 * 每个粒子有不同的大小、位置和动画延迟
 */
function initParticles() {
    const container = document.getElementById('particles-bg');
    if (!container) return;
    
    const particleCount = 30;
    let html = '';
    
    for (let i = 0; i < particleCount; i++) {
        // 随机生成粒子属性
        const size = Math.random() * 3 + 1;           // 大小：1-4px
        const x = Math.random() * 100;                 // 水平位置：0-100%
        const y = Math.random() * 100;                 // 垂直位置：0-100%
        const delay = Math.random() * 10;              // 动画延迟：0-10s
        const duration = Math.random() * 20 + 10;      // 动画时长：10-30s
        const opacity = Math.random() * 0.3 + 0.1;     // 透明度：0.1-0.4
        
        // 随机选择粒子颜色（蓝/紫/粉）
        const colors = ['#00d4ff', '#8b5cf6', '#ec4899'];
        const color = colors[Math.floor(Math.random() * colors.length)];
        
        html += `
            <div 
                class="absolute rounded-full animate-float"
                style="
                    width: ${size}px;
                    height: ${size}px;
                    left: ${x}%;
                    top: ${y}%;
                    background: ${color};
                    opacity: ${opacity};
                    animation-delay: ${delay}s;
                    animation-duration: ${duration}s;
                    box-shadow: 0 0 ${size * 3}px ${color};
                "
            ></div>
        `;
    }
    
    container.innerHTML = html;
}

/**
 * 初始化滚动监听
 * 
 * 监听页面滚动事件，用于：
 * 1. 导航栏滚动时增加阴影效果
 * 2. 元素进入视口时触发淡入动画（IntersectionObserver）
 */
function initScrollListener() {
    // 导航栏滚动效果
    const navbar = document.getElementById('navbar');
    window.addEventListener('scroll', () => {
        if (window.scrollY > 10) {
            navbar?.classList.add('shadow-lg', 'shadow-neon-blue/5');
        } else {
            navbar?.classList.remove('shadow-lg', 'shadow-neon-blue/5');
        }
    });
    
    // 使用 IntersectionObserver 实现滚动时的元素淡入
    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                    observer.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.1 } // 10% 可见时触发
    );
    
    // 观察所有需要动画的 section
    document.querySelectorAll('section').forEach(section => {
        section.style.opacity = '0';
        section.style.transform = 'translateY(20px)';
        section.style.transition = 'opacity 0.6s ease-out, transform 0.6s ease-out';
        observer.observe(section);
    });
}
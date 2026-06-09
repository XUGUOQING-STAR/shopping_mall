/**
 * ===== 购物车管理模块 =====
 * 
 * 本模块负责购物车的所有前端交互逻辑：
 * 1. 购物车侧边栏的打开/关闭动画
 * 2. 购物车商品列表的渲染和更新
 * 3. 商品数量的增减操作
 * 4. 删除单个商品和清空购物车
 * 5. 购物车徽章数量的实时更新
 * 6. 结算（创建订单）流程
 */

// ===== 购物车状态管理 =====

/** 购物车是否处于打开状态 */
let isCartOpen = false;

/** 购物车数据缓存（避免频繁请求后端） */
let cartData = { items: [], total_amount: 0, total_items: 0 };


// ===== 购物车侧边栏控制 =====

/**
 * 切换购物车侧边栏的显示/隐藏
 * 
 * 控制侧边栏的滑入/滑出动画，同时管理背景遮罩的淡入/淡出
 * 打开时会自动刷新购物车数据
 */
function toggleCart() {
    const sidebar = document.getElementById('cart-sidebar');
    const overlay = document.getElementById('cart-overlay');
    
    if (isCartOpen) {
        // ===== 关闭购物车 =====
        // 侧边栏滑出
        sidebar.style.transform = 'translateX(100%)';
        // 遮罩淡出
        overlay.style.opacity = '0';
        // 延迟隐藏遮罩（等待动画完成）
        setTimeout(() => {
            overlay.classList.add('hidden');
        }, 300);
        // 恢复页面滚动
        document.body.style.overflow = '';
    } else {
        // ===== 打开购物车 =====
        // 显示遮罩
        overlay.classList.remove('hidden');
        // 触发遮罩淡入（需要下一帧才能触发 transition）
        requestAnimationFrame(() => {
            overlay.style.opacity = '1';
        });
        // 侧边栏滑入
        sidebar.style.transform = 'translateX(0)';
        // 禁止页面滚动
        document.body.style.overflow = 'hidden';
        // 刷新购物车数据
        loadCart();
    }
    
    // 切换状态
    isCartOpen = !isCartOpen;
}


// ===== 购物车数据加载 =====

/**
 * 从后端加载购物车数据
 * 
 * 调用 API 获取最新的购物车内容，更新本地缓存并重新渲染界面
 * 包括购物车商品列表、总金额和徽章数量
 */
async function loadCart() {
    try {
        // 调用后端 API 获取购物车数据
        cartData = await cartApi.getCart();
        
        // 渲染购物车商品列表
        renderCartItems();
        
        // 更新导航栏购物车徽章
        updateCartBadge(cartData.total_items);
        
        // 更新底部合计金额
        updateCartTotal(cartData.total_amount);
    } catch (error) {
        console.error('[购物车] 加载失败:', error);
        showToast('加载购物车失败', 'error');
    }
}


// ===== 购物车渲染 =====

/**
 * 渲染购物车商品列表
 * 
 * 根据 cartData 缓存数据生成商品卡片 DOM
 * 每个商品卡片包含：图片、名称、价格、数量控制、小计、删除按钮
 * 购物车为空时显示空状态提示
 */
function renderCartItems() {
    const container = document.getElementById('cart-items');
    
    // 购物车为空时显示空状态
    if (!cartData.items || cartData.items.length === 0) {
        container.innerHTML = `
            <div class="flex flex-col items-center justify-center h-full text-gray-500">
                <svg class="w-16 h-16 mb-4 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 100 4 2 2 0 000-4z"/>
                </svg>
                <p class="text-sm">购物车空空如也</p>
                <p class="text-xs text-gray-600 mt-1">去挑选一些科技好物吧 🚀</p>
            </div>
        `;
        // 更新购物车件数显示
        document.getElementById('cart-count').textContent = '(0件商品)';
        return;
    }
    
    // 更新购物车件数显示
    document.getElementById('cart-count').textContent = `(${cartData.total_items}件商品)`;
    
    // 生成每个购物车商品的 HTML
    container.innerHTML = cartData.items.map((item, index) => `
        <div class="cart-item-card" style="animation-delay: ${index * 0.05}s">
            <div class="flex gap-3">
                <!-- 商品图片 -->
                <div class="w-16 h-16 rounded-lg overflow-hidden flex-shrink-0 bg-cyber-gray">
                    <img 
                        src="${item.product_image || 'https://via.placeholder.com/100'}" 
                        alt="${item.product_name}"
                        class="w-full h-full object-cover"
                        onerror="this.src='https://via.placeholder.com/100/1a1a2e/00d4ff?text=N'"
                    >
                </div>
                
                <!-- 商品信息 -->
                <div class="flex-1 min-w-0">
                    <h4 class="text-sm font-medium text-gray-200 truncate">${item.product_name}</h4>
                    <p class="text-neon-blue text-sm font-orbitron font-bold mt-1">¥${item.product_price.toFixed(2)}</p>
                    
                    <!-- 数量控制和小计 -->
                    <div class="flex items-center justify-between mt-2">
                        <!-- 数量增减按钮组 -->
                        <div class="flex items-center space-x-2">
                            <button 
                                onclick="updateQuantity(${item.id}, ${item.quantity - 1})"
                                class="qty-btn"
                                ${item.quantity <= 1 ? 'disabled style="opacity:0.3;cursor:not-allowed"' : ''}
                            >−</button>
                            <span class="text-sm font-medium w-6 text-center">${item.quantity}</span>
                            <button 
                                onclick="updateQuantity(${item.id}, ${item.quantity + 1})"
                                class="qty-btn"
                            >+</button>
                        </div>
                        <!-- 小计金额 -->
                        <span class="text-xs text-gray-400">小计: <span class="text-neon-purple font-orbitron">¥${item.subtotal.toFixed(2)}</span></span>
                    </div>
                </div>
                
                <!-- 删除按钮 -->
                <button 
                    onclick="removeCartItem(${item.id})"
                    class="self-start p-1 rounded-md hover:bg-neon-red/10 transition-colors group"
                    title="删除"
                >
                    <svg class="w-4 h-4 text-gray-500 group-hover:text-neon-red transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                    </svg>
                </button>
            </div>
        </div>
    `).join('');
}


/**
 * 更新购物车底部合计金额
 * 
 * @param {number} total - 总金额
 */
function updateCartTotal(total) {
    const totalEl = document.getElementById('cart-total');
    if (totalEl) {
        totalEl.textContent = `¥${total.toFixed(2)}`;
    }
}


// ===== 购物车操作 =====

/**
 * 添加商品到购物车
 * 
 * 调用后端 API 将指定商品添加到购物车，成功后更新徽章数量并显示提示
 * 
 * @param {number} productId - 商品 ID
 * @param {Event} event - 点击事件对象（用于阻止冒泡和获取按钮元素）
 */
async function addToCart(productId, event) {
    // 阻止事件冒泡（避免触发商品卡片的点击事件）
    if (event) {
        event.stopPropagation();
    }
    
    try {
        // 获取按钮元素用于加载状态
        const btn = event ? event.currentTarget : null;
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = '<span class="animate-spin inline-block">⏳</span> 添加中...';
        }
        
        // 调用后端 API 添加商品
        const result = await cartApi.addToCart(productId, 1);
        
        // 显示成功提示
        showToast(result.message || '已添加到购物车 ✅', 'success');
        
        // 刷新购物车数据（更新徽章数量）
        loadCart();
        
        // 恢复按钮状态
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '🛒 加入购物车';
        }
    } catch (error) {
        console.error('[购物车] 添加商品失败:', error);
        showToast(error.message || '添加失败', 'error');
        
        // 恢复按钮状态
        const btn = event ? event.currentTarget : null;
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '🛒 加入购物车';
        }
    }
}

/**
 * 更新购物车商品数量
 * 
 * 设置指定购物车项的新数量，数量为 0 时自动删除该商品
 * 
 * @param {number} itemId - 购物车记录 ID
 * @param {number} newQuantity - 新的数量
 */
async function updateQuantity(itemId, newQuantity) {
    // 数量不能小于 0
    if (newQuantity < 0) return;
    
    try {
        if (newQuantity === 0) {
            // 数量为 0 时直接删除
            await removeCartItem(itemId);
            return;
        }
        
        // 调用 API 更新数量
        await cartApi.updateCartItem(itemId, newQuantity);
        
        // 重新加载购物车数据
        await loadCart();
    } catch (error) {
        console.error('[购物车] 更新数量失败:', error);
        showToast(error.message || '更新失败', 'error');
    }
}

/**
 * 从购物车删除单个商品
 * 
 * 删除前会弹出确认提示，确认后调用 API 删除并刷新列表
 * 
 * @param {number} itemId - 购物车记录 ID
 */
async function removeCartItem(itemId) {
    try {
        // 调用 API 删除商品
        await cartApi.removeFromCart(itemId);
        
        showToast('已从购物车移除', 'info');
        
        // 重新加载购物车数据
        await loadCart();
    } catch (error) {
        console.error('[购物车] 删除商品失败:', error);
        showToast(error.message || '删除失败', 'error');
    }
}

/**
 * 清空购物车
 * 
 * 删除购物车中的所有商品，操作前会弹出确认提示
 */
async function clearCart() {
    // 购物车为空时不做操作
    if (!cartData.items || cartData.items.length === 0) {
        showToast('购物车已经是空的了', 'info');
        return;
    }
    
    // 确认操作
    if (!confirm('确定要清空购物车吗？此操作不可撤销。')) {
        return;
    }
    
    try {
        await cartApi.clearCart();
        showToast('购物车已清空', 'info');
        
        // 重新加载购物车
        await loadCart();
    } catch (error) {
        console.error('[购物车] 清空失败:', error);
        showToast(error.message || '清空失败', 'error');
    }
}


// ===== 结算流程 =====

/**
 * 创建订单（结算）
 * 
 * 从购物车结算，流程：
 * 1. 验证购物车非空
 * 2. 弹出确认对话框
 * 3. 调用后端 API 创建订单
 * 4. 成功后清空购物车并显示订单信息
 */
async function checkout() {
    // 检查购物车是否有商品
    if (!cartData.items || cartData.items.length === 0) {
        showToast('购物车为空，无法结算', 'error');
        return;
    }
    
    // 确认下单
    const confirmed = confirm(
        `确认下单？\n\n` +
        `商品数量：${cartData.total_items} 件\n` +
        `订单金额：¥${cartData.total_amount.toFixed(2)}`
    );
    
    if (!confirmed) return;
    
    try {
        // 禁用结算按钮，防止重复提交
        const checkoutBtn = document.getElementById('checkout-btn');
        if (checkoutBtn) {
            checkoutBtn.disabled = true;
            checkoutBtn.innerHTML = '<span class="animate-spin inline-block">⏳</span> 处理中...';
        }
        
        // 调用后端 API 创建订单
        const order = await orderApi.createOrder('默认地址 - 科技园区 A 栋 301');
        
        // 显示成功提示
        showToast(`🎉 订单创建成功！订单号：${order.order_number}`, 'success');
        
        // 关闭购物车侧边栏
        if (isCartOpen) {
            toggleCart();
        }
        
        // 重新加载购物车（应该已经为空）
        await loadCart();
        
        // 恢复结算按钮
        if (checkoutBtn) {
            checkoutBtn.disabled = false;
            checkoutBtn.innerHTML = '🛒 立即结算';
        }
    } catch (error) {
        console.error('[订单] 创建失败:', error);
        showToast(error.message || '订单创建失败', 'error');
        
        // 恢复结算按钮
        const checkoutBtn = document.getElementById('checkout-btn');
        if (checkoutBtn) {
            checkoutBtn.disabled = false;
            checkoutBtn.innerHTML = '🛒 立即结算';
        }
    }
}


// ===== 购物车徽章更新 =====

/**
 * 更新导航栏购物车徽章的显示数量
 * 
 * 当数量大于 0 时显示红色徽章并播放弹出动画
 * 当数量为 0 时隐藏徽章
 * 
 * @param {number} count - 购物车商品总件数
 */
function updateCartBadge(count) {
    const badge = document.getElementById('cart-badge');
    if (!badge) return;
    
    if (count > 0) {
        // 显示徽章，设置数量文本
        badge.textContent = count > 99 ? '99+' : count;
        badge.style.opacity = '1';
        badge.style.transform = 'scale(1)';
        // 播放弹出动画
        badge.classList.add('badge-pop');
        setTimeout(() => badge.classList.remove('badge-pop'), 300);
    } else {
        // 隐藏徽章
        badge.style.opacity = '0';
        badge.style.transform = 'scale(0)';
    }
}
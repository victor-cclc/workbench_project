// V2.2 缓存常量
const FOCUS_CACHE_KEY = 'cached_focus_ids';
let allTasksMap = new Map(); // 用于全局存储所有任务，便于查找

/**
 * 任务详情模态框：打开与填充
 */
function openTaskModal(task = null) {
    const modal = document.getElementById('task-details-modal');
    const form = document.getElementById('task-details-form');
    const title = document.getElementById('task-modal-title');

    if (!modal || !form || !title) return;

    const idEl = document.getElementById('task-modal-id');
    const nameEl = document.getElementById('task-modal-name');
    const energyEl = document.getElementById('task-modal-energy');
    const dueDateEl = document.getElementById('task-modal-due-date');
    const categoryEl = document.getElementById('task-modal-category');
    const urgentEl = document.getElementById('task-modal-is-urgent');

    if (task) {
        title.textContent = '编辑任务';
        idEl.value = task.id;
        nameEl.value = task.name || '';
        energyEl.value = task.energy_level || 'Medium';
        urgentEl.checked = !!task.is_urgent;
        categoryEl.value = task.category || '';
        if (task.due_date) {
            // 兼容日期字符串：仅取 YYYY-MM-DD
            const dateStr = ('' + task.due_date).slice(0, 10);
            dueDateEl.value = dateStr;
        } else {
            dueDateEl.value = '';
        }
    } else {
        title.textContent = '创建新任务';
        idEl.value = '';
        nameEl.value = '';
        energyEl.value = 'Medium';
        urgentEl.checked = false;
        categoryEl.value = '';
        dueDateEl.value = '';
    }

    modal.showModal();
}

/**
 * V2.2 辅助函数：只负责渲染 AI 焦点列表
 */
function renderAiFocus(tasks) {
    const focusList = document.getElementById('ai-focus-content'); // 对应新版容器 ID
    focusList.innerHTML = ''; // 清空旧列表
    
    if (!tasks || tasks.length === 0) {
        focusList.innerHTML = '<p>暂无焦点任务。点击"获取新焦点"来加载。</p>';
        return;
    }

    // 创建列表容器
    const ul = document.createElement('ul');
    ul.className = 'contrast';
    
    tasks.forEach(task => {
        // --- [JS LOG] ---
        console.log("[JS LOG 2/2] Rendering task:", task.id, task.name);
        // --- [JS LOG] ---
        // 复用 V1.0 创建任务项的逻辑
        const li = document.createElement('li');
        li.className = 'task-item';
        if (task.is_completed) {
            li.classList.add('completed');
        }
        li.dataset.taskId = task.id;

        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.className = 'task-checkbox'; // 统一 class
        checkbox.dataset.taskId = task.id; // 统一 data-task-id
        checkbox.checked = task.is_completed || false;

        const taskName = document.createElement('strong');
        taskName.textContent = task.name;
        
        label.appendChild(checkbox);
        label.appendChild(document.createTextNode(' '));
        label.appendChild(taskName);
        
        // 如果有 AI 建议，添加它
        if (task.ai_reason) {
            const aiReason = document.createElement('small');
            aiReason.textContent = `AI 建议: ${task.ai_reason}`;
            aiReason.style.display = 'block';
            aiReason.style.marginTop = '0.5rem';
            aiReason.style.opacity = '0.7';
            label.appendChild(aiReason);
        }

        li.appendChild(label);
        ul.appendChild(li);
    });
    
    focusList.appendChild(ul);
}

/**
 * V2.2 API 调用函数：获取、缓存并渲染
 */
async function fetchAndRenderAIFocus() {
    console.log('Fetching new AI focus from API...');
    const focusList = document.getElementById('ai-focus-content');
    focusList.innerHTML = '<p>正在获取 AI 焦点...</p>';

    // 使用 Promise 链以便精确插入提供的代码块
    fetch('/api/tasks/ai-focus')
        .then(response => {
            if (!response.ok) throw new Error('API request failed');
            return response.text();
        })
        .then(html_content => {
            const aiFocusContent = document.getElementById('ai-focus-content');
            if (!aiFocusContent) {
                console.error("[JS ERROR] Element 'ai-focus-content' not found!");
                return;
            }
            // 渲染 HTML
            aiFocusContent.innerHTML = html_content;
            // 关键：存入本地缓存
            localStorage.setItem('aiFocusCache', html_content);
        })
        .catch(error => {
            console.error('[JS ERROR] Failed to fetch AI focus:', error);
            const aiFocusContent = document.getElementById('ai-focus-content');
            if (aiFocusContent) {
                aiFocusContent.innerHTML = '<p style="color: red;">加载 AI 焦点失败，请检查控制台和后端日志。</p>';
            }
        });
}

// V2.3 提取：AI 贴士（Jarvis）全局加载函数，便于在不同业务事件后智能触发
async function loadJarvisTip() {
    const tipWidget = document.getElementById('jarvis-tip-widget');
    const tipContent = document.getElementById('jarvis-tip-content');
    if (!tipWidget || !tipContent) return;

    console.log("V2.3 [Silent Jarvis]: Checking for tips...");
    try {
        const response = await fetch('/api/jarvis/tips');
        if (!response.ok) throw new Error('Network response was not ok');
        const data = await response.json();

        if (data.tip) {
            tipContent.textContent = data.tip;
            tipWidget.classList.remove('hidden');
            tipWidget.hidden = false;
        } else {
            tipWidget.classList.add('hidden');
            tipWidget.hidden = true;
        }
    } catch (error) {
        console.error('V2.3 [Silent Jarvis]: Error fetching tip:', error);
        tipWidget.classList.add('hidden');
        tipWidget.hidden = true;
    }
}

/**
 * V2.2 从缓存或 API 加载 AI 焦点
 */
function loadAIFocus() {
    const aiFocusContainer = document.getElementById('ai-focus-content');
    const cachedFocus = localStorage.getItem('aiFocusCache');

    if (cachedFocus) {
        // 关键：立即从缓存加载
        aiFocusContainer.innerHTML = cachedFocus;
    } else {
        // 仅在缓存为空时才显示加载中并去获取
        aiFocusContainer.innerHTML = '<p>正在获取 AI 焦点...</p>';
        fetchAndRenderAIFocus();
    }
}

/**
 * V2.2 辅助函数：从 V1.0 的 createTaskElement 提取
 */
function createTaskElement(task) {
    const li = document.createElement('li');
    li.className = 'task-item';
    if (task.is_completed) {
        li.classList.add('completed');
    }
    if (task.is_urgent) {
        li.style.border = '1px solid red';
    }
    li.dataset.taskId = task.id;

    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.className = 'task-checkbox'; // 添加统一的 class
    checkbox.dataset.taskId = task.id; // 在 checkbox 上也添加 data-task-id
    checkbox.checked = task.is_completed;

    const spanName = document.createElement('span');
    spanName.className = 'task-name'; // 添加 task-name 类以应用 Flexbox 样式
    spanName.textContent = task.name;

    // 编辑按钮
    const editBtn = document.createElement('button');
    editBtn.className = 'outline secondary small edit-task-btn';
    editBtn.textContent = '编辑';
    editBtn.dataset.taskId = task.id;

    // --- [A.5.2 修复：添加删除按钮] ---
    const deleteBtn = document.createElement('button');
    // 使用 Pico.css 样式使其小巧、次要且在右侧
    deleteBtn.className = 'outline secondary small delete-task-btn'; 
    deleteBtn.textContent = '删除';
    deleteBtn.setAttribute('data-id', task.id);
    

    // 按正确顺序组装 (复选框, 名称, 编辑按钮, 删除按钮)
    li.appendChild(checkbox);
    li.appendChild(spanName);
    li.appendChild(editBtn);
    li.appendChild(deleteBtn); // <-- 添加按钮

    return li;
}



/**
 * V2.2 核心：加载所有任务 (GET)
 */
async function loadTasks() {
    try {
        const response = await fetch('/api/tasks/');
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const tasks = await response.json();

        // V2.2 新增：填充全局 Map
        allTasksMap.clear();
        tasks.forEach(task => {
            allTasksMap.set(task.id, task);
        });

        // V2.2 新增：任务加载完成（不在此处加载 AI 焦点，由 DOMContentLoaded 统一调用 loadAIFocus()）

    } catch (error) {
        console.error("Failed to load tasks:", error);
    }
}

/**
 * V2.2 核心：切换任务状态 (PUT)
 */
async function toggleTask(taskId, checkboxElement) {
    try {
        // [V1.0 确认] 确保 V1.0 的切换 API 是 /toggle
        const response = await fetch(`/api/tasks/${taskId}/toggle`, {
            method: 'PUT'
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const updatedTask = await response.json();

        // 更新 UI
        checkboxElement.checked = updatedTask.is_completed;
        const li = checkboxElement.closest('li');
        if (li) {
            li.classList.toggle('completed', updatedTask.is_completed);
        }

        // V2.2 核心：任务完成后，后台静默更新 AI 焦点
        if (updatedTask.is_completed) {
            console.log('[核心] 任务已完成，后台更新 AI 焦点...');
            // 后台静默调用 fetchAndRenderAIFocus() 刷新缓存
            fetchAndRenderAIFocus();
            // V2.3 新增：智能触发 AI 贴士（仅在真正完成任务时）
            if (typeof loadJarvisTip === 'function') {
                loadJarvisTip();
            }
        }

        // V2.2 更新全局 Map 中的任务状态
        if (allTasksMap.has(parseInt(taskId))) {
            allTasksMap.set(parseInt(taskId), updatedTask);
        }

    } catch (error) {
        console.error(`Failed to toggle task ${taskId}:`, error);
    }
}


/**
 * V2.2 核心：魔法添加提交函数
 */
async function submitMagicAdd() {
    const magicInput = document.getElementById('magic-add-input');
    const text = magicInput.value.trim();
    if (!text) return;

    magicInput.placeholder = '正在解析...';
    
    try {
        // [V2.2 修复] 确保 V1.0 魔法 API 是 /api/process-task 
        const response = await fetch('/api/process-task', { // <--- 已修复
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text }) 
        });
        if (!response.ok) throw new Error('魔法添加失败');
        
        magicInput.value = '';
        magicInput.placeholder = '粘贴文本... (Shift+Enter 换行)';
        loadTasks(); // 重新加载所有任务

    } catch (error) {
        console.error('Magic Add failed:', error);
        alert('魔法添加失败，请检查控制台。');
        magicInput.placeholder = '粘贴文本... (Shift+Enter 换行)';
    }
}


/**
 * V2.2 核心：DOM 加载完毕后，启动所有逻辑
 */
document.addEventListener('DOMContentLoaded', () => {

    // --- V2.2 监听器 ---
    
    // --- 模态框关闭逻辑 ---
    const taskModal = document.getElementById('task-details-modal');
    if (taskModal) {
        // 1. 处理 "X" 关闭按钮
        const closeModalBtn = taskModal.querySelector('.close');
        if (closeModalBtn) {
            closeModalBtn.addEventListener('click', (e) => {
                e.preventDefault();
                taskModal.close();
            });
        }
        // 2. 点击模态框外部（背景）关闭
        taskModal.addEventListener('click', (event) => {
            if (event.target === taskModal) {
                taskModal.close();
            }
        });
    }
    
    // 1. [用户自添加] 顶部的"输入新任务"表单
    const addTaskForm = document.getElementById('add-task-form');
    const taskNameInput = document.getElementById('task-name-input');
    if (addTaskForm && taskNameInput) {
        addTaskForm.addEventListener('submit', async (event) => {
            event.preventDefault();
            const name = taskNameInput.value.trim();
            if (!name) return;

            try {
                const response = await fetch('/api/tasks/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: name })
                });
                if (!response.ok) throw new Error('Failed to add task');
                
                taskNameInput.value = '';
                loadTasks(); // 重新加载所有任务

            } catch (error) {
                console.error('Failed to add task:', error);
            }
        });
    }

    // 2. [V2.2 两栏] 魔法添加快速输入
    const magicForm = document.getElementById('magic-add-form');
    const magicInput = document.getElementById('magic-add-input');
    
    if (magicForm && magicInput) {
        // 传统提交（例如，如果在 textarea 之外按 Enter）
        magicForm.addEventListener('submit', (e) => {
            e.preventDefault();
            submitMagicAdd();
        });

        // [V2.2 新增] 添加 Shift+Enter 逻辑
        magicInput.addEventListener('keydown', (e) => {
            // 检查是否是 Enter 键 且 *没有* 按下 Shift 键
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault(); // 阻止默认的换行
                submitMagicAdd();   // 调用我们的提交函数
            }
            // 如果按下了 Shift+Enter，则不执行任何操作，允许默认的换行
        });
    }

    // 3. [V2.2 两栏] 灵感速记快速输入
    const inboxForm = document.getElementById('inbox-add-form');
    const inboxInput = document.getElementById('inbox-add-input');
    if (inboxForm && inboxInput) {
        inboxForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const text = inboxInput.value.trim();
            if (!text) return;

            try {
                const response = await fetch('/api/inbox/', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content: text }) 
                });
                if (!response.ok) throw new Error('灵感速记失败');
                
                inboxInput.value = '';
                inboxInput.placeholder = '已存入回顾区！';
                setTimeout(() => { inboxInput.placeholder = '灵光一闪...'; }, 2000);

            } catch (error) {
                console.error('Inbox Add failed:', error);
                alert('灵感速记失败，请检查控制台。');
            }
        });
    }

    // 4. [V2.2 缓存] AI 焦点刷新按钮
    const refreshFocusBtn = document.getElementById('get-ai-focus-btn');
    if (refreshFocusBtn) {
        const originalBtnText = refreshFocusBtn.innerHTML;
        refreshFocusBtn.addEventListener('click', async () => {
            try {
                refreshFocusBtn.disabled = true;
                refreshFocusBtn.textContent = '正在整理任务箱...';

                const tagResponse = await fetch('/api/tasks/auto-tag', { method: 'POST' });
                if (!tagResponse.ok) {
                    console.warn('自动贴标失败，但仍将继续获取焦点。');
                }

                refreshFocusBtn.textContent = '正在获取今日焦点...';

                // 直接调用后端 HTML 端点并渲染
                const focusResp = await fetch('/api/tasks/ai-focus');
                if (!focusResp.ok) throw new Error('获取 AI 焦点失败');
                const htmlFragment = await focusResp.text();
                const aiFocusContent = document.getElementById('ai-focus-content');
                if (aiFocusContent) {
                    aiFocusContent.innerHTML = htmlFragment;
                    localStorage.setItem('aiFocusCache', htmlFragment);
                }
            } catch (error) {
                console.error('获取焦点流程失败:', error);
                const aiFocusContent = document.getElementById('ai-focus-content');
                if (aiFocusContent) {
                    aiFocusContent.innerHTML = '<p class="error">加载 AI 焦点失败。</p>';
                }
            } finally {
                refreshFocusBtn.disabled = false;
                refreshFocusBtn.textContent = originalBtnText;
            }
        });
    }

    // --- 激活"快速添加 (回车)"表单 ---
    const quickAddTaskForm = document.getElementById('quick-add-task-form');
    
    if (quickAddTaskForm) {
        quickAddTaskForm.addEventListener('submit', function(event) {
            event.preventDefault(); // 阻止表单默认提交
            
            const input = document.getElementById('quick-add-task-input');
            const energySelect = document.getElementById('quick-energy-level');
            const urgentCheckbox = document.getElementById('quick-is-urgent');
            const dueDateInput = document.getElementById('quick-due-date');
            const taskName = input.value;
            
            if (!taskName) return; // 防止提交空任务
            
            // 1. 准备任务数据 (使用合理的默认值)
            const taskData = {
                name: taskName,
                category: "科研",       // 默认分类
                energy_level: energySelect ? energySelect.value : "Medium",
                is_urgent: urgentCheckbox ? !!urgentCheckbox.checked : false,
                due_date: dueDateInput && dueDateInput.value ? dueDateInput.value : null
            };

            // 2. 发送 POST 请求到 /api/tasks/
            fetch('/api/tasks/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(taskData)
            })
            .then(response => {
                if (!response.ok) throw new Error('网络响应错误');
                return response.json();
            })
            .then(createdTask => {
                console.log('快速添加任务成功:', createdTask);
                
                // 3. 清空输入框
                input.value = '';
                if (urgentCheckbox) urgentCheckbox.checked = false;
                if (energySelect) energySelect.value = 'Medium';
                if (dueDateInput) dueDateInput.value = '';
                
                // 4. (关键) 强制刷新 AI 焦点 (已缓存)
                if (typeof fetchAndRenderAIFocus === 'function') {
                    fetchAndRenderAIFocus(); 
                }
            })
            .catch(error => {
                console.error('快速创建任务失败:', error);
            });
        });
    }

    // 5. [V2.2 核心] 事件委托：统一处理所有任务复选框
    // 修复：使用 document 作为委托容器，以支持模态框内的 checkbox
    document.addEventListener('change', (event) => {
        if (event.target.matches('.task-checkbox')) {
            const taskId = event.target.dataset.taskId;
            if (taskId) {
                toggleTask(taskId, event.target);
            }
        }
    });

    // --- 激活 "AI 焦点" 区域的复选框 ---
    const aiFocusContainer = document.getElementById('ai-focus-content');
    if (aiFocusContainer) {
        // 使用事件委托，支持动态添加的内容
        aiFocusContainer.addEventListener('change', async (event) => {
            // 检查是否是焦点区域内的复选框
            if (event.target.matches('.task-checkbox')) {
                console.log("AI 焦点复选框被点击");
                
                const taskId = event.target.dataset.taskId;
                if (!taskId) return;

                // 1. 调用现有的 toggleTask 函数
                try {
                    await toggleTask(taskId, event.target); 
                    
                    // 2. 成功后，立即重新获取焦点（无论任务是否完成都刷新）
                    // 因为推荐任务列表应该根据最新状态更新
                    if (typeof fetchAndRenderAIFocus === 'function') {
                        console.log("正在自动刷新 AI 焦点...");
                        // 添加一个小延迟，给用户视觉反馈，同时让 toggleTask 中的刷新先完成
                        setTimeout(() => {
                            fetchAndRenderAIFocus();
                        }, 500);
                    }

                } catch (error) {
                    console.error('在 AI 焦点区域切换任务失败:', error);
                    // 即使失败，也撤销勾选
                    event.target.checked = !event.target.checked;
                }
            }
        });
    } else {
        console.warn("未找到 'ai-focus-content' 容器用于附加监听器。");
    }

    // --- 修复：为编辑按钮添加统一的委托监听器 ---
    document.addEventListener('click', async (event) => {
        const editBtn = event.target.closest('.edit-task-btn');
        if (editBtn) {
            console.log("DEBUG: 编辑按钮被点击");
            event.preventDefault();
            const taskId = parseInt(editBtn.dataset.taskId, 10);
            if (allTasksMap && allTasksMap.has(taskId)) {
                const task = allTasksMap.get(taskId);
                openTaskModal(task);
            } else {
                console.error('CRITICAL: 无法在 allTasksMap 中找到 task ID:', taskId);
                alert('错误：无法加载任务数据。');
            }
            return;
        }
    });

    // 5.1 [V3 AI 焦点] 事件委托：捕获 AI 动态 HTML 的点击（按钮与可勾选任务）
    const aiFocusPanel = document.getElementById('ai-focus-panel');
    if (aiFocusPanel) {
        aiFocusPanel.addEventListener('click', function(event) {
            // 检查：是否点击了 AI 建议的任务？
            const suggestedTaskDiv = event.target.closest('.ai-task-suggestion');
            if (suggestedTaskDiv) {
                const checkbox = suggestedTaskDiv.querySelector('input[type="checkbox"]');
                const taskId = suggestedTaskDiv.dataset.taskId;

                if (checkbox && taskId) {
                    // 如果点击的不是 checkbox 本身，手动切换它的状态
                    if (event.target.tagName !== 'INPUT') {
                        checkbox.checked = !checkbox.checked;
                    }

                    console.log(`AI 焦点任务 [${taskId}] 状态切换为: ${checkbox.checked}`);

                    // 调用已有切换逻辑
                    toggleTask(taskId, checkbox);

                    // 临时视觉反馈（前端立即响应）
                    suggestedTaskDiv.style.textDecoration = checkbox.checked ? 'line-through' : '';
                    suggestedTaskDiv.style.opacity = checkbox.checked ? '0.5' : '1';
                }
                return; // 处理完毕
            }

            // 检查：是否点击了导航按钮？(如 <button id="ai-nav-review">)
            if (event.target && event.target.id === 'ai-nav-review') {
                window.location.href = 'review.html';
            }
        });
    } else {
        console.error("未能找到 AI 焦点父容器 '#ai-focus-panel' 来绑定事件委托。");
    }

    // --- [A.5.2 修复：为删除按钮添加事件委托] ---
    // 使用 document 作为事件委托，支持模态框和 AI 焦点列表
    document.addEventListener('click', async (event) => {
        // 仅在所有任务模态框内处理删除
        const inAllTasksModal = event.target.closest('#all-tasks-modal');
        if (!inAllTasksModal) return;

        if (event.target.classList.contains('delete-task-btn')) {
            const taskId = event.target.getAttribute('data-id');
            if (!confirm(`确定要永久删除任务 #${taskId} 吗？`)) {
                return; // 用户取消
            }

            try {
                const response = await fetch(`/api/tasks/${taskId}`, {
                    method: 'DELETE'
                });

                if (response.status === 204) {
                    // 成功 (HTTP 204 No Content)
                    const li = event.target.closest('li');
                    if (li) li.remove();
                    allTasksMap.delete(parseInt(taskId));
                    // 重新渲染 AI 焦点与任务
                    loadAIFocus();
                    loadTasks();
                } else {
                    const errorData = await response.json();
                    console.error('Failed to delete task:', errorData.detail);
                    alert(`删除失败: ${errorData.detail}`);
                }
            } catch (error) {
                console.error('Error during delete fetch:', error);
                alert('删除任务时发生网络错误。');
            }
        }
    });

    // 6. [V2.3 贾维斯] 智能贴士（全局函数 + 定时器，仅首载与定期，不绑定导航）
    const tipWidget = document.getElementById('jarvis-tip-widget');
    const tipContent = document.getElementById('jarvis-tip-content');
    if (tipWidget && tipContent) {
        const JARVIS_POLL_INTERVAL_MS = 5 * 60 * 1000; // 每 5 分钟

        // 仅在本浏览器会话首次进入时触发一次初始加载
        const jarvisInitFlag = sessionStorage.getItem('jarvis_tip_initialized') === '1';
        if (!jarvisInitFlag) {
            setTimeout(() => { if (typeof loadJarvisTip === 'function') loadJarvisTip(); }, 3000);
            sessionStorage.setItem('jarvis_tip_initialized', '1');
        }

        // 定时器保持低频轮询（与导航无关）
        setInterval(() => { if (typeof loadJarvisTip === 'function') loadJarvisTip(); }, JARVIS_POLL_INTERVAL_MS);
    }


    // 7. [模态框] "查看所有任务" 按钮点击事件
    const showAllTasksBtn = document.getElementById('show-all-tasks-btn');
    const allTasksModal = document.getElementById('all-tasks-modal');
    const modalTaskList = document.getElementById('modal-task-list-ul');
    
    if (showAllTasksBtn && allTasksModal) {
        showAllTasksBtn.addEventListener('click', () => {
            // 填充模态框中的任务列表
            modalTaskList.innerHTML = '';
            allTasksMap.forEach(task => {
                const taskElement = createTaskElement(task);
                modalTaskList.appendChild(taskElement);
            });
            // 显示模态框
            allTasksModal.showModal();
        });
    }

    // 7.1 [模态框] 打开“创建新任务”详情
    const openNewTaskBtn = document.getElementById('open-new-task-modal-btn');
    if (openNewTaskBtn) {
        openNewTaskBtn.addEventListener('click', () => openTaskModal(null));
    }

    // 7.2 [模态框] 提交保存（创建/编辑）
    const taskDetailsForm = document.getElementById('task-details-form');
    const taskDetailsModal = document.getElementById('task-details-modal');
    if (taskDetailsForm && taskDetailsModal) {
        taskDetailsForm.addEventListener('submit', async (event) => {
            event.preventDefault();

            const id = document.getElementById('task-modal-id').value.trim();
            const name = document.getElementById('task-modal-name').value.trim();
            const energy = document.getElementById('task-modal-energy').value;
            const dueDate = document.getElementById('task-modal-due-date').value;
            const category = document.getElementById('task-modal-category').value.trim();
            const isUrgent = document.getElementById('task-modal-is-urgent').checked;

            if (!name) return;

            const taskData = {
                name: name,
                energy_level: energy || 'Medium',
                is_urgent: !!isUrgent,
                due_date: dueDate || null,
                category: category || ''
            };

            try {
                if (id) {
                    // 编辑模式：更新属性
                    const resp = await fetch(`/api/tasks/${id}/attributes`, {
                        method: 'PUT',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(taskData)
                    });
                    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                    const updated = await resp.json();
                    allTasksMap.set(parseInt(id), updated);
                } else {
                    // 创建模式
                    const resp = await fetch('/api/tasks/', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(taskData)
                    });
                    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                    const created = await resp.json();
                    allTasksMap.set(created.id, created);
                }

                // 关闭模态框并刷新数据与列表
                taskDetailsModal.close();
                await loadTasks();

                // 如果“所有任务”模态框打开，则刷新其任务列表
                const allTasksModalEl = document.getElementById('all-tasks-modal');
                const listEl = document.getElementById('modal-task-list-ul');
                if (allTasksModalEl && allTasksModalEl.open && listEl) {
                    listEl.innerHTML = '';
                    allTasksMap.forEach(task => {
                        listEl.appendChild(createTaskElement(task));
                    });
                }

                // 同步刷新 AI 焦点缓存
                if (typeof fetchAndRenderAIFocus === 'function') {
                    fetchAndRenderAIFocus();
                }
            } catch (err) {
                console.error('保存任务失败:', err);
                alert('保存失败，请稍后再试');
            }
        });
    }
    
    // 8. [模态框] 关闭按钮事件
    const closeModalBtns = document.querySelectorAll('.close-modal');
    closeModalBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            if (btn.closest('dialog')) {
                btn.closest('dialog').close();
            }
        });
    });

    // --- V2.2 启动！ ---
    // 移除 V1.0 延迟加载，立即启动
    loadTasks();
    // 加载 AI 焦点（优先从缓存加载）
    loadAIFocus();
    // 加载扩展占位数据
    if (document.getElementById('extension-content')) {
        loadExtensionData();
    }
});


// --- V2.1 [模块B] 静默贾维斯：工作会话追踪 ---
// (这些在 DOMContentLoaded 之外是正确的)

window.addEventListener('load', () => {
    console.log('V2.1 [Silent Jarvis]: Page loaded. Sending session start signal...');
    fetch('/api/sessions/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    }).catch(error => {
        console.error('V2.1 [Silent Jarvis]: Error sending start signal:', error);
    });
});

window.addEventListener('beforeunload', () => {
    console.log('V2.1 [Silent Jarvis]: Page closing. Sending session stop signal...');
    navigator.sendBeacon('/api/sessions/stop');
});

// 扩展：回测监控占位数据加载
async function loadExtensionData() {
    try {
        const response = await fetch('/api/extensions/backtest-status');
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        const container = document.getElementById('extension-content');
        if (container) {
            container.innerHTML = '';
            const p = document.createElement('p');
            p.textContent = data.message || '暂无状态。';
            container.appendChild(p);
        }
    } catch (err) {
        console.error('加载扩展接口失败:', err);
        const container = document.getElementById('extension-content');
        if (container) {
            container.innerHTML = '<p>扩展接口加载失败。</p>';
        }
    }
}

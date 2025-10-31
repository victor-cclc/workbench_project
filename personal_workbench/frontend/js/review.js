document.addEventListener('DOMContentLoaded', () => {
    console.log("V2.2 [Module C]: Review.js loaded with Modal support.");
    loadInboxItems(); // V2.1 [模块C] 已有 
    
	// 每日复盘提交：POST /api/logs/
	const logForm = document.getElementById('log-form');
	const energySummaryEl = document.getElementById('energy-summary');
	const nextDayPriorityEl = document.getElementById('next-day-priority');

	if (logForm && energySummaryEl && nextDayPriorityEl) {
		logForm.addEventListener('submit', (event) => {
			event.preventDefault();

			const summary = energySummaryEl.value.trim();
			const priority = nextDayPriorityEl.value.trim();
			if (!summary && !priority) return;

			fetch('/api/logs/', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					energy_summary: summary,
					next_day_priority: priority
				})
			})
			.then(response => {
				if (!response.ok) {
					throw new Error(`HTTP error! status: ${response.status}`);
				}
				return response.json ? response.json() : null;
			})
            .then(() => {
                energySummaryEl.value = '';
                nextDayPriorityEl.value = '';
            })
			.catch(error => {
				console.error('Failed to submit daily log:', error);
			});
		});
	}

    // V2.2 Phase A.4: 灵感转任务表单提交
    const convertInboxForm = document.getElementById('convert-inbox-form');
    if (convertInboxForm) {
        convertInboxForm.addEventListener('submit', async (event) => {
            event.preventDefault();

            const inboxId = document.getElementById('modal-inbox-id').value;
            const taskName = document.getElementById('modal-task-name').value.trim();
            const category = document.getElementById('modal-task-category').value;
            const energyLevelRaw = document.getElementById('modal-task-energy').value;
            const dueDate = document.getElementById('modal-task-due-date').value;
            const isUrgent = document.getElementById('modal-task-urgent').checked;

            if (!taskName) return;

            // 映射中文精力等级到英文枚举值（双重保障）
            const energyLevelMap = {
                '高': 'High',
                '中': 'Medium',
                '低': 'Low',
                'High': 'High',    // 已为英文时保持不变
                'Medium': 'Medium',
                'Low': 'Low'
            };
            const energyLevel = energyLevelMap[energyLevelRaw] || 'Medium'; // 默认值为 Medium

            try {
                // V2.2: 创建任务时包含所有高级字段
                const taskData = {
                    name: taskName,
                    category: category,
                    energy_level: energyLevel,
                    is_urgent: isUrgent
                };

                // 只有当用户提供了截止日期时，才添加到请求中
                if (dueDate) {
                    taskData.due_date = dueDate;
                }

                const taskResponse = await fetch('/api/tasks/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(taskData)
                });

                if (!taskResponse.ok) throw new Error('创建任务失败');

                // 删除收件箱条目（不显示确认对话框）
                await handleDeleteInbox(inboxId, false);

                // 关闭模态框
                const modal = document.getElementById('modal-convert-inbox');
                if (modal && modal instanceof HTMLDialogElement) {
                    modal.close();
                }

            } catch (error) {
                console.error('Error converting inbox to task:', error);
                alert('转换失败，请检查控制台。');
            }
        });
    }
});

/**
 * 加载 V1.0 的 Inbox 列表
 */
async function loadInboxItems() {
    const container = document.getElementById('inbox-list-container');
    try {
        // V1.0 API (来自 prompt2.0.txt 基座)
        const response = await fetch('/api/inbox/'); 
        const items = await response.json();
        
        if (items.length === 0) {
            container.innerHTML = "<p>收件箱已清空，做得好！</p>";
            return;
        }

        // 使用 V2.1 蓝图的 "article" 样式渲染
        container.innerHTML = ''; // 清空加载提示
        items.forEach(item => {
            const el = document.createElement('article');
            
            // 创建内容段落
            const contentP = document.createElement('p');
            contentP.textContent = item.content;
            
            // 创建 footer
            const footer = document.createElement('footer');
            
            // 创建"转为任务"按钮
            const convertBtn = document.createElement('button');
            convertBtn.className = 'secondary';
            convertBtn.dataset.id = item.id;
            convertBtn.textContent = '转为任务';
            convertBtn.onclick = () => handleConvertToTask(item.id, item.content);
            
            // 创建"删除"按钮
            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'contrast';
            deleteBtn.dataset.id = item.id;
            deleteBtn.textContent = '删除';
            deleteBtn.onclick = () => handleDeleteInbox(item.id);
            
            footer.appendChild(convertBtn);
            footer.appendChild(deleteBtn);
            
            el.appendChild(contentP);
            el.appendChild(footer);
            container.appendChild(el);
        });

    } catch (error) {
        console.error("Error loading inbox:", error);
        container.innerHTML = "<p>加载收件箱失败，请刷新。</p>";
    }
}

/**
 * 处理：删除 Inbox 条目 (V1.0 API)
 * @param {number} inboxId - Inbox 条目 ID
 * @param {boolean} confirmRequired - 是否需要用户确认（默认 true，但在转换任务时为 false）
 */
async function handleDeleteInbox(inboxId, confirmRequired = true) {
    if (confirmRequired && !confirm('确认删除这条灵感吗？')) return;

    try {
        // V1.0 API (来自 prompt2.0.txt 基座)
        await fetch(`/api/inbox/${inboxId}`, { method: 'DELETE' });
        // 刷新列表
        loadInboxItems(); 
    } catch (error) {
        console.error('Error deleting inbox item:', error);
        alert('删除失败');
    }
}

/**
 * V2.2 Phase A.4: Pico.css 模态框切换函数
 * 参考：https://picocss.com/docs/modal.html
 */
function toggleModal(event) {
    event.preventDefault();
    const modalId = event.target.dataset.target;
    const modal = document.getElementById(modalId);
    
    if (modal && modal instanceof HTMLDialogElement) {
        modal.hasAttribute('open') ? modal.close() : modal.showModal();
    }
}

/**
 * 处理：将 Inbox 转换为 Task (V2.2 Modal 升级)
 * 不再使用 prompt()，而是打开专业的模态框
 */
async function handleConvertToTask(inboxId, content) {
    // V2.2: 填充模态框数据
    document.getElementById('modal-inbox-id').value = inboxId;
    document.getElementById('modal-inbox-text').textContent = content;
    document.getElementById('modal-task-name').value = content;
    
    // 打开模态框
    const modal = document.getElementById('modal-convert-inbox');
    if (modal && modal instanceof HTMLDialogElement) {
        modal.showModal();
    }
}

// 历史复盘迁移至 analytics 页面


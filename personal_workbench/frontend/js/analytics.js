/* V2.2 Phase B - 战略规划区 (analytics.js) - B.3.5 强制修复 */

// ----------------------------------------------------
// 1. 页面加载时的入口点
// ----------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
  const planWeekBtn = document.getElementById('plan-week-btn');

  // --- V2.5 Tabs 切换逻辑 ---
  const tabs = document.querySelectorAll('.analytics-tabs a[role="tab"]');
  const panes = document.querySelectorAll('.analytics-panes .tab-pane');

  if (tabs && panes) {
    tabs.forEach((tab) => {
      tab.addEventListener('click', (e) => {
        e.preventDefault();
        // 1. 重置所有标签和面板
        tabs.forEach((t) => {
          t.classList.remove('active');
          t.setAttribute('aria-selected', 'false');
        });
        panes.forEach((p) => p.classList.remove('active'));

        // 2. 激活点击的标签
        tab.classList.add('active');
        tab.setAttribute('aria-selected', 'true');

        // 3. 激活对应的面板
        const targetPaneId = tab.getAttribute('href');
        const targetPane = document.querySelector(targetPaneId);
        if (targetPane) {
          targetPane.classList.add('active');
        }
      });
    });
  }

  // 页面加载时，渲染已规划的任务到周视图网格
  loadAndRenderWeeklyTasks();
  // 页面加载时，加载复盘档案
  loadHistoricalLogs();

  // 为 "启动 AI 周规划" 按钮添加事件监听器
  if (planWeekBtn) {
    planWeekBtn.addEventListener('click', handlePlanWeekClick);
  } else {
    console.error("V2.2 ERROR: 'plan-week-btn' not found!");
  }
});

// ----------------------------------------------------
// 2. 核心功能：点击 "启动 AI 周规划"
// ----------------------------------------------------
async function handlePlanWeekClick() {
  const btn = document.getElementById('plan-week-btn');
  if (!btn) return;

  try {
    // a. 设置加载状态 (低摩擦反馈)
    btn.setAttribute('aria-busy', 'true');
    btn.textContent = 'AI 规划中，请稍候...';
    btn.disabled = true;

    // b. 调用 B.2 创建的后端 AI
    const response = await fetch('/api/strategy/plan-week', {
      method: 'POST'
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || 'AI 规划失败');
    }

    const result = await response.json();
    alert(result.message); // 显示成功消息

    // c. 关键：AI 规划后，立即重新加载并渲染网格
    await loadAndRenderWeeklyTasks();
  } catch (error) {
    console.error('Error planning week:', error);
    alert(`AI 规划时出错: ${error.message}`);
  } finally {
    // d. 恢复按钮状态
    btn.setAttribute('aria-busy', 'false');
    btn.textContent = '启动 AI 周规划';
    btn.disabled = false;
  }
}

// ----------------------------------------------------
// 3. 核心功能：加载并渲染任务到网格
// ----------------------------------------------------
async function loadAndRenderWeeklyTasks() {
  try {
    // 清理所有单元格内容
    document.querySelectorAll('.week-day-cell').forEach((cell) => {
      cell.innerHTML = '';
    });

    // b. 获取所有未完成的任务 (Task C 修复)
    const response = await fetch('/api/tasks/');
    if (!response.ok) throw new Error('无法获取任务');
    const tasks = await response.json();

    // 渲染任务：将有 due_date 的任务分配到对应 weekday cell
    tasks.forEach((task) => {
      if (!task.due_date) return;
      const weekdayId = getWeekdayIdFromDate(task.due_date);
      if (!weekdayId) return;

      const cell = document.getElementById(weekdayId);
      if (!cell) return;

      const item = document.createElement('div');
      item.className = 'calendar-task-item';
      item.title = `ID: ${task.id}`;
      item.textContent = task.name;
      cell.appendChild(item);
    });
  } catch (error) {
    console.error('Error loading weekly tasks:', error);
  }
}

// ----------------------------------------------------
// 4. UI 构建器 (来自 B.1.1)
// ----------------------------------------------------
// 根据日期字符串返回对应的 day cell 元素 ID
function getWeekdayIdFromDate(dateString) {
  const utcDateStr = dateString.includes('T') ? `${dateString}Z` : `${dateString}T00:00:00Z`;
  const date = new Date(utcDateStr);
  const weekday = date.getUTCDay(); // 0=周日..6=周六
  switch (weekday) {
    case 1: return 'day-mon';
    case 2: return 'day-tue';
    case 3: return 'day-wed';
    case 4: return 'day-thu';
    case 5: return 'day-fri';
    case 6: return 'day-sat';
    case 0: return 'day-sun';
    default: return null;
  }
}

// ----------------------------------------------------
// 5. 辅助工具：日期/时间转换器 (遵循 A.3.1)
// ----------------------------------------------------
// 旧的时段映射逻辑已移除，采用纯 weekday 落位

// 旧的 timetable DOM 构建逻辑移除，交由 HTML 静态结构承担

// 确保 DOM 加载后运行
document.addEventListener('DOMContentLoaded', () => {
  loadAnalyticsSummary();
});
// 加载复盘档案（历史复盘列表）
async function loadHistoricalLogs() {
  const container = document.getElementById('logs-list');
  if (!container) return;
  container.innerHTML = '';

  try {
    const response = await fetch('/api/logs/');
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const logs = await response.json();

    if (!logs || logs.length === 0) {
      container.innerHTML = '<p>暂无历史复盘记录。</p>';
      return;
    }

    logs.forEach((log) => {
      const details = document.createElement('details');
      const localDate = new Date(log.created_at).toLocaleDateString('sv-SE');
      details.innerHTML = `
        <summary><strong>${localDate}</strong> - ${
          (log.next_day_priority || '').substring(0, 30)
        }...</summary>
        <p><strong>精力总结:</strong> ${log.energy_summary || ''}</p>
        <p><strong>明日核心:</strong> ${log.next_day_priority || ''}</p>
      `;
      container.appendChild(details);
    });
  } catch (error) {
    console.error('Failed to load historical logs:', error);
    container.innerHTML = '<p>加载历史复盘失败。</p>';
  }
}

async function loadAnalyticsSummary() {
  // 1. 获取用于显示数据的 HTML 元素
  const tasksEl = document.getElementById('stats-tasks-completed');
  const sessionsEl = document.getElementById('stats-sessions-logged');
  const focusEl = document.getElementById('stats-focus-time');

  try {
    // [V2.1 约束] 确保 GET 请求使用尾部斜杠
    const response = await fetch('/api/analytics/summary/');
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const summary = await response.json();

    // 2. 将获取的数据填充到 HTML 元素中
    tasksEl.textContent = summary.total_tasks_completed;
    sessionsEl.textContent = summary.total_sessions_logged;
    focusEl.textContent = `${summary.total_focus_time_minutes} 分钟`; // 添加单位

  } catch (error) {
    console.error('Failed to load analytics summary:', error);
    // 在出错时显示提示信息
    if (tasksEl) tasksEl.textContent = 'N/A';
    if (sessionsEl) sessionsEl.textContent = 'N/A';
    if (focusEl) focusEl.textContent = '加载失败';
  }
}

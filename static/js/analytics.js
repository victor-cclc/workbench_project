// 确保 DOM 加载后运行
/* V2.2 Phase B - 战略规划区 (analytics.js) */

// ---------------------------------------------------- // 1. 页面加载时的入口点 // ----------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
  const planWeekBtn = document.getElementById('plan-week-btn');

  // 构建 7x5 网格 UI
  buildTimetableUI();

  // (关键) 页面加载时，立即加载并渲染已规划的任务
  loadAndRenderWeeklyTasks();

  // 为 "启动 AI 周规划" 按钮添加事件监听器
  if (planWeekBtn) {
    planWeekBtn.addEventListener('click', handlePlanWeekClick);
  }
});

// ---------------------------------------------------- // 2. 核心功能：点击 "启动 AI 周规划" // ----------------------------------------------------
async function handlePlanWeekClick() {
  const btn = document.getElementById('plan-week-btn');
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
    alert(result.message); // 显示成功消息, e.g., "成功更新了 17 / 17 个任务..."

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

// ---------------------------------------------------- // 3. 核心功能：加载并渲染任务到网格 // ----------------------------------------------------
async function loadAndRenderWeeklyTasks() {
  try {
    // a. 清理旧网格
    document.querySelectorAll('.task-slot').forEach(slot => {
      slot.innerHTML = '';
    });

    // b. 获取所有未完成的任务 (Task C 修复)
    const response = await fetch('/api/tasks/');
    if (!response.ok) throw new Error('无法获取任务');
    const tasks = await response.json();

    // c. 渲染任务
    tasks.forEach(task => {
      // 只渲染那些被 AI 规划过 (有 due_date) 的任务
      if (task.due_date) {
        const slotInfo = getSlotFromDate(task.due_date);

        if (slotInfo) {
          // 找到对应的格子
          const cellSelector = `.timeslot-cell[data-day="${slotInfo.day}"][data-slot="${slotInfo.slot}"]`;
          const cell = document.querySelector(cellSelector);

          if (cell) {
            // 找到该格子里的一个空位 (V2.2 要求每个时段 2 格)
            const taskSlot = cell.querySelector('.task-slot:empty');
            if (taskSlot) {
              // 渲染任务
              taskSlot.innerHTML = `
                <small title="ID: ${task.id}">${task.name}</small>
              `;
            }
          }
        }
      }
    });
  } catch (error) {
    console.error('Error loading weekly tasks:', error);
  }
}

// ---------------------------------------------------- // 4. UI 构建器 (来自 B.1.1) // ----------------------------------------------------
function buildTimetableUI() {
  const timetable = document.getElementById('weekly-timetable');
  if (!timetable) return;
  timetable.innerHTML = '';

  // (周日是 0，周一是 1 ... 周六是 6)
  const days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
  const timeslots = ['上午', '午休', '下午', '晚饭', '晚上'];

  days.forEach(day => {
    const dayColumn = document.createElement('article');
    dayColumn.className = 'day-column';
    dayColumn.innerHTML = `<header><strong>${day}</strong></header>`;

    timeslots.forEach(slotName => {
      const cell = document.createElement('div');
      cell.className = 'timeslot-cell';
      cell.setAttribute('data-day', day);
      cell.setAttribute('data-slot', slotName);

      if (slotName === '午休' || slotName === '晚饭') {
        cell.classList.add('break-time');
        cell.innerHTML = `<small>${slotName}</small>`;
      } else {
        cell.innerHTML = `
          <div class="task-slot" data-slot-index="1"></div>
          <div class="task-slot" data-slot-index="2"></div>
        `;
      }
      dayColumn.appendChild(cell);
    });
    timetable.appendChild(dayColumn);
  });
}

// ---------------------------------------------------- // 5. 辅助工具：日期/时间转换器 // ----------------------------------------------------
function getSlotFromDate(dateString) {
  // (遵循 A.3.1: 我们处理的是 Naive UTC 字符串)
  // 确保 JS Date() 正确解析 'YYYY-MM-DDTHH:MM:SS'
  const utcDateStr = dateString.includes('T') ? dateString + 'Z' : dateString + 'T00:00:00Z';
  const date = new Date(utcDateStr);

  const dayMap = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  const day = dayMap[date.getUTCDay()];

  // 匹配 B.2 中 AI Prompt 的时间规则
  const hour = date.getUTCHours();
  let slot = null;

  if (hour >= 0 && hour < 12) slot = '上午';
  else if (hour >= 12 && hour < 18) slot = '下午';
  else slot = '晚上';

  return { day, slot };
}
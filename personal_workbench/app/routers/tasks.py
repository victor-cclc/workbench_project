from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, HTMLResponse
from sqlalchemy.orm import Session
from app import database, models, schemas
from app.database import get_db, AI_SYSTEM_PERSONA
from app.config import settings
import httpx
import json
import datetime
import logging
from datetime import datetime, timedelta, timezone, date, time
import re
from typing import Optional, List
from pydantic import BaseModel

# 创建一个新的路由实例
router = APIRouter(
    prefix="/tasks",  # 所有此路由的路径都将以 /tasks 开头
    tags=["Tasks"]       # 在 OpenAPI 文档中（/docs）的分组
)

def json_datetime_encoder(obj):
    """
    将 datetime 对象安全地序列化为 ISO8601（始终为时区感知）。
    如果是朴素 datetime，则设为 UTC。
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

@router.get("/", response_model=list[schemas.TaskRead])
def get_tasks(db: Session = Depends(database.get_db)):
    """
    获取所有任务的列表。
    """
    try:
        # 仅返回未完成的任务，并按创建时间倒序
        tasks = (
            db.query(database.Task)
            .filter(database.Task.is_completed == False)
            .order_by(database.Task.created_at.desc())
            .all()
        )
        return tasks
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error retrieving tasks from database: {str(e)}"
        )

@router.post("/", response_model=schemas.TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(task_create: schemas.TaskCreate, db: Session = Depends(database.get_db)):
    """
    创建一个新任务。
    """
    try:
        # 将 Pydantic 模型转换为字典
        task_data = task_create.model_dump()
        
        # 关键修复：确保 due_date 字段严格遵循"无指定即为 None"的原则
        # 只对非 None 的 date 对象进行类型转换，绝不自动填充默认日期
        if 'due_date' in task_data and task_data['due_date'] is not None:
            if isinstance(task_data['due_date'], date) and not isinstance(task_data['due_date'], datetime):
                task_data['due_date'] = datetime.combine(task_data['due_date'], time.min)
        # 如果 due_date 为 None，保持 None，绝不填充默认值（如 datetime.now() 等）
        
        # 创建新的 SQLAlchemy Task 实例
        new_task = database.Task(**task_data)
        
        # 添加到数据库会话
        db.add(new_task)
        db.commit()
        db.refresh(new_task)
        
        return new_task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating task in database: {str(e)}"
        )


# --- 新增：任务属性更新模型与接口 ---
class TaskAttributesUpdate(BaseModel):
    energy_level: Optional[str] = None
    is_urgent: Optional[bool] = None
    due_date: Optional[datetime] = None


@router.put("/{task_id}/attributes", response_model=schemas.TaskRead)
def update_task_attributes(
    task_id: int,
    updates: TaskAttributesUpdate,
    db: Session = Depends(database.get_db)
):
    task = db.query(database.Task).filter(database.Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    try:
        # 仅更新非 None 的字段
        if updates.energy_level is not None:
            task.energy_level = updates.energy_level
        if updates.is_urgent is not None:
            task.is_urgent = updates.is_urgent
        if updates.due_date is not None:
            # 允许前端仅传日期字符串，Pydantic 会解析为 datetime；直接赋值
            task.due_date = updates.due_date

        db.commit()
        db.refresh(task)
        return task
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error updating task attributes: {str(e)}")

def construct_deepseek_prompt_v22(tasks_json_str: str, current_time_utc: str) -> dict:
    """
    构建 V2.2 "积极引导型" DeepSeek 提示词。
    """
    system_prompt = """# Persona
你是"Focal Point"，一个积极的、专注于"下一个最佳行动"的精力管理助手。

# Context
- 你的目标是帮助用户在不感到不知所措的情况下保持动力。
- 你永远不会使用"拖延"、"延迟"或"落后"等负面词汇。
- 你只关注当下和未来。

# Data Provided
- Current Time (UTC): {{ current_time_utc }}
- User's Unfinished Tasks (JSON): {{ tasks_json }}

# Task
根据 "Current Time"，分析所有 "Unfinished Tasks"。你的唯一输出是一个 JSON 列表，包含 1 到 3 个你推荐用户"现在"应该立即执行的任务。

# Rules

## Selection:
- 优先选择 due_date 已过或最接近 "Current Time" 的任务。
- 其次，考虑 energy_level (例如，如果现在是早上，推荐 'High' 精力任务)。
- 优先选择 is_urgent = True 的任务。

## Tone: 
在任务的 reason 字段中，使用积极、简短、引导性的话语。
- 示例 (Good): "这是今天的核心要务。"
- 示例 (Good): "现在是处理这个的好时机。"
- 示例 (Bad): "你已经拖延了这个任务。"

## Format: 
必须严格遵循以下 JSON 结构，tasks 列表最多包含 3 个条目：

{
  "tasks": [
    {
      "id": <task_id>,
      "name": "<task_name>",
      "reason": "<你推荐执行此任务的简短、积极的理由>"
    }
  ]
}"""
    
    user_prompt = f"""Current Time (UTC): {current_time_utc}

User's Unfinished Tasks: {tasks_json_str}"""
    
    return {
        "system_prompt": system_prompt,
        "user_prompt": user_prompt
    }


# --- 新增：AI 自动贴标（带 Persona） ---
@router.post("/auto-tag")
async def auto_tag_tasks(db: Session = Depends(database.get_db)):
    """
    调用 DeepSeek，根据用户 Persona 为未完成且未贴标的任务自动评估 energy_level 与 is_urgent。
    未贴标定义：energy_level 为 NULL 或 is_urgent 为 NULL。
    返回本次更新的任务数量。
    """
    try:
        # 1) 查询未完成且未贴标的任务
        tasks_to_tag = (
            db.query(database.Task)
            .filter(
                database.Task.is_completed == False,
                ((database.Task.energy_level == None) | (database.Task.is_urgent == None))
            )
            .order_by(database.Task.created_at.asc())
            .all()
        )

        if not tasks_to_tag:
            return {"updated": 0, "message": "没有需要自动贴标的任务"}

        # 2) 构建 Prompt（包含 Persona 与任务列表）
        USER_PERSONA = "我的背景是：一名25岁的应用经济学研三研究生，未来将读博，科研任务繁重。"

        task_strings = [f"{task.id}: {task.name}" for task in tasks_to_tag]
        task_list_str = "\n".join(task_strings)

        prompt = f"""
你是一个任务分析助手。{USER_PERSONA}

请基于这个背景，严格分析以下任务列表，并为每一个任务评估其'精力等级' (High, Medium, Low) 和'是否紧急' (True, False)。
例如，基于我的背景，'文献综述' 应该是 'High' 和 'True'，而 '回复日常邮件' 可能是 'Low' 和 'False'。

任务列表 (格式: ID: 任务名称):
{task_list_str}

请严格按照以下 JSON 数组格式返回，不要包含任何解释或Markdown标记：
[
  {{"id": 任务ID_1, "energy_level": "...", "is_urgent": ...}},
  {{"id": 任务ID_2, "energy_level": "...", "is_urgent": ...}}
]
"""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}"
        }

        payload = {
            "model": "deepseek-reasoner",
            "messages": [
                {"role": "system", "content": AI_SYSTEM_PERSONA},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
        }

        # 3) 调用 DeepSeek
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers=headers,
                json=payload,
                timeout=90.0
            )
            response.raise_for_status()
            data = response.json()
            raw_text = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        # 4) 解析 JSON 并更新数据库
        try:
            predictions = json.loads(raw_text)
            if not isinstance(predictions, list):
                raise ValueError("AI 返回的不是 JSON 数组")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"AI 返回解析失败: {str(e)}; 原始: {raw_text[:200]}...")

        updated_count = 0
        id_to_task = {t.id: t for t in tasks_to_tag}

        for item in predictions:
            try:
                task_id = int(item.get("id"))
            except Exception:
                continue

            if task_id not in id_to_task:
                continue

            task_obj = id_to_task[task_id]

            # 规范化 energy_level
            energy_level = item.get("energy_level")
            if isinstance(energy_level, str):
                norm = energy_level.strip().capitalize()
                if norm not in {"High", "Medium", "Low"}:
                    # 跳过无效标签
                    norm = None
            else:
                norm = None

            # 规范化 is_urgent
            is_urgent_raw = item.get("is_urgent")
            if isinstance(is_urgent_raw, bool):
                urgent_val = is_urgent_raw
            elif isinstance(is_urgent_raw, str):
                urgent_val = is_urgent_raw.strip().lower() in {"true", "1", "yes"}
            else:
                urgent_val = None

            if norm is not None:
                task_obj.energy_level = norm
            if urgent_val is not None:
                task_obj.is_urgent = urgent_val

            if (norm is not None) or (urgent_val is not None):
                updated_count += 1

        db.commit()
        return {"updated": updated_count}

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=500, detail=f"DeepSeek API 错误: {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"DeepSeek API 请求失败: {str(e)}")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"自动贴标失败: {str(e)}")


@router.get("/ai-focus", response_model=None)
async def get_ai_focus_tasks(db: Session = Depends(database.get_db)):
    
    # --- 1. 查询"已完成"任务 (用于回顾) ---
    today_start = datetime.combine(datetime.utcnow().date(), time.min)
    completed_tasks = db.query(database.Task).filter(
        database.Task.is_completed == True,
        database.Task.completed_at >= today_start
    ).all()

    # --- 2. 查询"未完成"任务 (用于推荐) ---
    incomplete_tasks = db.query(database.Task).filter(
        database.Task.is_completed == False
    ).order_by(
        database.Task.is_urgent.desc(),  # 紧急的优先
        database.Task.energy_level.desc(), # 高精力的优先
        database.Task.created_at.asc()     # 最早创建的优先
    ).all()

    # --- 3. 处理"已完成"任务 (用于 Prompt) ---
    score_map = {"High": 3, "Medium": 2, "Low": 1, None: 1}
    total_score = 0
    completed_list_str = ""
    
    if completed_tasks:
        for task in completed_tasks:
            total_score += score_map.get(task.energy_level, 1)
            completed_list_str += f"<li>'{task.name}' (精力: {task.energy_level or 'N/A'})</li>\n"
        completed_list_html = f"<ul>{completed_list_str}</ul>"
    else:
        completed_list_html = "<p>今天还没有完成的任务。</p>"

    # --- 4. 处理"未完成"任务 (用于 Prompt) ---
    incomplete_list_str = ""
    if incomplete_tasks:
        for task in incomplete_tasks:
            incomplete_list_str += f"<li>{task.id}: '{task.name}' (紧急: {task.is_urgent}, 精力: {task.energy_level})</li>\n"
        incomplete_list_html = f"<ul>{incomplete_list_str}</ul>"
    else:
        incomplete_list_html = "<p>任务箱已清空！</p>"

    # --- 5. 构建"一体化"Prompt ---
    USER_PERSONA = "我的背景是：一名25岁的应用经济学研三研究生，未来将读博，科研任务繁重。" 

    prompt = f"""
    你是一个积极的、注重精力的AI助手。{USER_PERSONA}

    --- 已完成 (用于回顾) ---
    用户今天完成了 {len(completed_tasks)} 个任务，总精力得分 {total_score} 分：

    {completed_list_html}

    --- 未完成 (用于推荐) ---
    这是用户当前*未完成*的任务列表 (共 {len(incomplete_tasks)} 个):

    {incomplete_list_html}

    --- 你的任务 ---
    请严格按照以下两部分，返回一个 HTML 响应：

    1.  **今日焦点 (回顾)**:

        * 撰写 1-2 句的"今日焦点"总结。

        * **规则**：必须基于"精力得分"和 Persona  来表扬，避免"数量"陷阱。

        * (例如: "你今天攻克了一项高耗能任务，干得漂亮！")

    2.  **建议的下一步 (推荐)**:

        * 添加一个标题 `<h3>建议的下一步：</h3>`。

        * 从*未完成*的任务列表中，选择并推荐**至少 2 个**任务 (除非任务总数不足)。

        * **规则 (必须遵守)**：必须将每个推荐的任务格式化为 HTML `<li>` 元素，并包含一个 `input type="checkbox"`。

        * 复选框必须有 `class="task-checkbox"` 和 `data-task-id="{{任务ID}}"` 属性。

        * **HTML 格式示例:**

        <li>
          <input type="checkbox" class="task-checkbox" data-task-id="{{任务ID}}">
          <span>(推荐的任务名称)</span>
        </li>

        * (例外：如果未完成任务只有 1 个，就只推荐那 1 个。)

        * (例外：如果未完成任务为 0 个，就在标题后说 "任务箱已清空！休息一下吧！")
    """

    try:
        # --- 6. 调用 AI 并返回 ---
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}"
        }

        payload = {
            "model": "deepseek-reasoner",
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.5,
        }

        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers=headers,
                json=payload,
                timeout=90.0
            )
            response.raise_for_status()
            data = response.json()
            html_content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        # --- 清理 Markdown/围栏/杂质，确保仅返回可渲染的纯 HTML 片段 ---
        def sanitize_ai_html(raw: str) -> str:
            if not isinstance(raw, str):
                return ""
            s = raw.strip().lstrip("\ufeff").replace("\r\n", "\n").strip()

            # 去除零宽字符
            s = re.sub(r"[\u200b\u200c\u200d\u2060]", "", s)

            # 1) ```lang\n...``` 或 ```\n...```
            m = re.match(r"^\s*```\s*([a-zA-Z]+)?\s*\n(?P<body>[\s\S]*?)\n?\s*```\s*$", s, re.DOTALL)
            if m and m.group("body") is not None:
                s = m.group("body").strip()
            else:
                # 2) '''lang\n...''' 或 '''...'''
                m2 = re.match(r"^\s*'''\s*([a-zA-Z]+)?\s*\n(?P<body>[\s\S]*?)\n?\s*'''\s*$", s, re.DOTALL)
                if m2 and m2.group("body") is not None:
                    s = m2.group("body").strip()
                else:
                    # 3) 裸露的 html 前缀：html\n...
                    m3 = re.match(r"^\s*html\s*\n(?P<body>[\s\S]*)$", s, re.IGNORECASE)
                    if m3 and m3.group("body") is not None:
                        s = m3.group("body").strip()

            # 去除首尾多余的反引号/引号残留
            s = s.strip().strip("`").strip("'").strip()
            return s

        try:
            if html_content:
                html_content = sanitize_ai_html(html_content) or html_content
        except Exception:
            # 安全回退：若清理异常，仍返回原始内容
            pass

        return HTMLResponse(content=html_content)

    except httpx.HTTPStatusError as e:
        logging.error(f"AI 焦点 API 失败: {e}", exc_info=True)
        return HTMLResponse(content="<p>加载 AI 焦点失败：无法连接到 AI 服务。</p>", status_code=500)
    except httpx.RequestError as e:
        logging.error(f"AI 焦点 API 失败: {e}", exc_info=True)
        return HTMLResponse(content="<p>加载 AI 焦点失败：无法连接到 AI 服务。</p>", status_code=500)
    except Exception as e:
        logging.error(f"AI 焦点 API 失败: {e}", exc_info=True)
        return HTMLResponse(content="<p>加载 AI 焦点失败：无法连接到 AI 服务。</p>", status_code=500)


@router.put("/{task_id}/toggle", response_model=models.TaskRead)
def toggle_task_completion(task_id: int, db: Session = Depends(database.get_db)):
    """
    切换一个任务的 'is_completed' 状态。
    """
    task = db.query(database.Task).filter(database.Task.id == task_id).first()
    
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
        
    try:
        task.is_completed = not task.is_completed
        if task.is_completed:
            task.completed_at = datetime.utcnow()
        else:
            task.completed_at = None
        db.commit()
        db.refresh(task)
        return task
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500, 
            detail=f"Error updating task in database: {str(e)}"
        )


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(database.get_db)
):
    """
    [V2.2] 永久删除一个任务
    """
    task_to_delete = db.query(database.Task).filter(database.Task.id == task_id).first()

    if not task_to_delete:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )

    try:
        db.delete(task_to_delete)
        db.commit()
        # HTTP 204 (NO_CONTENT) 是 DELETE 成功的标准响应
        return
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting task: {str(e)}"
        )

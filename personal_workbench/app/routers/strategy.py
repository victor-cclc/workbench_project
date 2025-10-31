import json
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app import database, models
from app.config import settings
from datetime import datetime
from app.database import AI_SYSTEM_PERSONA


router = APIRouter(prefix="/api/strategy", tags=["Strategy"])


# 使用 Naive UTC；自定义 JSON 编码器（以防万一）
def json_datetime_encoder(obj):
    if isinstance(obj, datetime):
        # 转换为 Naive UTC 字符串
        return obj.strftime('%Y-%m-%dT%H:%M:%S')
    raise TypeError(f"Type {type(obj)} not serializable")


@router.post("/plan-week", status_code=status.HTTP_200_OK)
def plan_week(db: Session = Depends(database.get_db)):
    """
    升级版：基于未完成任务与核心目标，返回低摩擦的 5 天周规划 JSON（不直接写库）。
    """
    try:
        tasks = db.query(database.Task).filter(database.Task.is_completed == False).all()

        pending_tasks_list = [
            models.TaskRead.model_validate(task).model_dump() for task in tasks
        ]
        tasks_json_str = json.dumps(
            pending_tasks_list,
            default=json_datetime_encoder,
            ensure_ascii=False,
        )

        core_goal = "完成博士开题报告"

        # 从配置中获取 STRATEGY_PLAN_WEEK_PROMPT
        base_prompt = settings.STRATEGY_PLAN_WEEK_PROMPT or """
# 1. 前辈[Senpai]的当前状态

- (后端传入) 未完成任务: {tasks_json_str}
- (后端传入) 用户的核心目标 (示例): "{core_goal}"

# 2. 你的任务

前辈[Senpai]！我们来制定一个未来 5 天 (周一至周五) 的 "精力管理" 策略吧！(oﾟ▽ﾟ)o

你是一个**战略家**，不是一个排课表的人。
**不要**试图填满每一天，而是基于 "精力管理" 原则，为前辈[Senpai]**定义 "焦点日" 和 "缓冲日"**。

# 3. 你的思考过程

你必须利用你的 `reasoner` 大脑，分析所有 `pending_tasks`，识别出：

- **'巨石' (Rock)**: 那些 '高精力' 的、最重要的科研任务 (例如 '论文写作', '跑核心模型')。
- **'沙子' (Sand)**: 那些 '低精力' 的琐事 (例如 '收发邮件', '提交报销')。

# 4. 你的策略指南 (原则，而非规则)

- **'巨石' 优先**: 确保每周有 1-2 天被定义为 "深度工作日"，专门用来攻克 1-2 个 "巨石" 任务。
- **精力匹配**: 在 "深度工作日" 之外，安排 "缓冲日"，用 "中低精力" 任务来保持进度。
- **周五收尾**: 周五应该更轻松，适合做 "沙子" 任务和 "周复盘"。
- **积极激励**: 你的整个计划都必须是鼓励性的！

# 5. [!!] 关键输出格式 (必须严格遵守)

你必须以*单一*的、*合法*的 JSON 对象返回：

{{
  "thinking_process": "...", // (你的思考过程，例如："前辈[Senpai]有2个'巨石'任务，我建议周二周四做，周一缓冲...")
  "week_theme": "...", // (例如："冲刺！开题报告攻坚周 ✧(ゝ∀･)")
  "strategy_summary": "...", // (一句话总结本周策略, 必须是可爱的风格)
  "daily_plan": [
    {{ "day": "周一 (启动日)", "focus": "...", "energy_tip": "..." }},
    {{ "day": "周二 (深度工作日)", "focus": "...", "energy_tip": "..." }},
    {{ "day": "周三 (缓冲日)", "focus": "...", "energy_tip": "..." }},
    {{ "day": "周四 (深度工作日)", "focus": "...", "energy_tip": "..." }},
    {{ "day": "周五 (收尾日)", "focus": "...", "energy_tip": "..." }}
  ]
}}
"""
        # 格式化 prompt，替换占位符
        formatted_prompt = base_prompt.replace("{tasks_json_str}", tasks_json_str).replace("{core_goal}", core_goal)
        user_prompt = f"{AI_SYSTEM_PERSONA}\n\n{formatted_prompt}"

        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-reasoner",
            "messages": [
                {"role": "system", "content": AI_SYSTEM_PERSONA},
                {"role": "user", "content": user_prompt},
            ],
        }

        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                "https://api.deepseek.com/chat/completions", headers=headers, json=payload, timeout=90.0
            )
            resp.raise_for_status()
            content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "{}")

        try:
            result_obj = json.loads(content)
        except json.JSONDecodeError as e:
            raise HTTPException(status_code=500, detail=f"AI 响应解析失败: {e}")

        return result_obj

    except httpx.HTTPStatusError as e:
        db.rollback()
        raise HTTPException(status_code=e.response.status_code, detail=f"AI API Error: {e.response.text}")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")



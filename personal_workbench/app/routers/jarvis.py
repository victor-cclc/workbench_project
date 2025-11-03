from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import httpx
from app.config import settings
from .. import database, models
from app.database import AI_SYSTEM_PERSONA


router = APIRouter(prefix="/api/jarvis", tags=["Jarvis"])


@router.get("/tips", response_model=models.JarvisTip)
def get_jarvis_tips(db: Session = Depends(database.get_db)):
    """
    升级版：调用 LLM 返回单条“静默贴士”。
    """
    # 保留少量上下文用于潜在增强（不强制）
    try:
        active_session = db.query(database.WorkSessions).filter(database.WorkSessions.session_end == None).order_by(database.WorkSessions.session_start.desc()).first()
        inbox_count = db.query(database.Inbox).count()
    except Exception:
        active_session = None
        inbox_count = None

    # 从配置中获取 JARVIS_TIPS_PROMPT
    base_prompt = settings.JARVIS_TIPS_PROMPT or """
# 你的任务
仅返回一条 (Single String) 简短、深刻、且高度相关的 "静默贴士"。
这条贴士将显示在用户的工作台上，必须符合他的 "精力管理" 哲学和 "博士生" 身份。

# 贴士主题库 (请从中抽取灵感，用你可爱的风格说出来)

    关于深度工作: (例如："前辈！保护好你的 '高精力' 时段哦，那可是你最宝贵的科研资产！(๑•̀ㅂ•́)و✧")

    关于低摩擦: (例如："如果一个任务启动摩擦力太大，说明它还没被正确分解啦... 让我们把它切成小块！")

    关于正向反馈: (例如："完成一个小任务不是 '分心'，是为启动 '大任务' 积攒动能！嘿咻~")

    关于休息: (例如："高效的科研不是比谁做得久，而是比谁恢复得快！前辈，休息一下吧？(´• ω •`)")

    关于量化思维: (例如："像对待回测数据一样对待你的精力：记录、分析、优化！")

    关于博士生心态: (例如："有 '冒名顶替综合症'？别怕！你走的每一步都算数！")

    关于阅读文献: (例如："读文献不是为了 '读完'，而是为了 '找到有用的'。")

    关于数据分析: (例如："代码跑不通？先去倒杯水，答案有时会自己蹦出来~ (oﾟ▽ﾟ)o")

请只返回贴士的文本内容，不要包含任何多余的词汇。
"""
    user_prompt = f"{AI_SYSTEM_PERSONA}\n\n{base_prompt}"

    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-reasoner",
                    "temperature": 1.5,
                    "messages": [
                        {"role": "system", "content": AI_SYSTEM_PERSONA},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=30.0,
            )
            r.raise_for_status()
            tip = r.json().get("choices", [{}])[0].get("message", {}).get("content", None)
            return models.JarvisTip(tip=tip)
    except Exception as e:
        print(f"Jarvis Tips LLM Error: {e}")
        return models.JarvisTip(tip=None)


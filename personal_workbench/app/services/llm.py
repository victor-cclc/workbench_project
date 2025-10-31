import httpx
import json
from datetime import datetime
from pydantic import TypeAdapter, ValidationError
from ..models import MagicTaskOutput  # 从 app.models 导入
from ..config import settings
from ..database import AI_SYSTEM_PERSONA

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"

# 全局 Persona：所有 DeepSeek 调用共享

# 定义一个 Pydantic 类型适配器，用于验证 LLM 返回的 *列表*
TaskOutputListAdapter = TypeAdapter(list[MagicTaskOutput])


def _map_energy_level_cn_to_en(level: str | None) -> str:
    if not level:
        return "Medium"
    mapping = {
        "高": "High",
        "中": "Medium",
        "低": "Low",
        "High": "High",
        "Medium": "Medium",
        "Low": "Low",
    }
    return mapping.get(level, "Medium")


def _parse_due_date_maybe_iso(date_str: str | None):
    """
    解析日期字符串为 datetime 对象。
    关键：如果输入为 None 或空字符串，必须返回 None，绝不自动填充默认日期。
    """
    if not date_str:
        return None  # 严格遵循"无指定即为 None"的原则
    try:
        # 兼容 YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS
        if len(date_str) == 10:
            return datetime.fromisoformat(date_str)
        return datetime.fromisoformat(date_str.replace(" ", "T"))
    except Exception:
        # 解析失败时返回 None，绝不返回默认日期
        return None


async def parse_text_with_deepseek(text: str) -> list[MagicTaskOutput]:
    """
    使用全局 Persona，并按“魔法添加”规范从原始文本中抽取结构化任务，
    然后映射为内部模型 MagicTaskOutput 列表。
    """
    api_key = settings.DEEPSEEK_API_KEY

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    # 从配置中获取 MAGIC_ADD_PROMPT，如果没有配置则使用默认值
    base_prompt = settings.MAGIC_ADD_PROMPT or """
# 用户输入 (原始文本)
{text}

# 你的任务
作为用户的 "科研助手"，仔细分析上述原始文本。文本可能来自导师的聊天记录或会议纪要。
你的目标是**提取所有可操作的、具体化的任务**。

# 输出格式
你必须严格以 JSON 数组的格式返回，即使只有一个任务。
每个任务对象必须包含以下字段：
- `task_name`: (String) 任务的简洁描述。
- `category`: (String) 自动分类 (例如：'科研', '学习', '生活', '行政')。
- `due_date`: (String) 截止日期 (ISO 8601 格式 'YYYY-MM-DD')。如果未明确提及，设为 null。
- `energy_level`: (String) 预估精力 ('高', '中', '低')。'科研' 或 '写作' 通常是 '高'。'提交报销' 是 '低'。
- `is_urgent`: (Boolean) 是否紧急。

如果原始文本中没有可提取的任务，请返回一个空数组 `[]`。
"""
    # 格式化 prompt，替换 {text} 占位符
    formatted_prompt = base_prompt.replace("{text}", text)
    user_prompt = f"{AI_SYSTEM_PERSONA}\n\n{formatted_prompt}"

    payload = {
        "model": "reasoner",
        "messages": [
            {"role": "system", "content": AI_SYSTEM_PERSONA},
            {"role": "user", "content": user_prompt}
        ],
        # 需要返回 JSON 数组
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(DEEPSEEK_API_URL, headers=headers, json=payload)
            response.raise_for_status()

            data = response.json()
            llm_output_str = data.get("choices", [{}])[0].get("message", {}).get("content", "[]")

            try:
                parsed_json = json.loads(llm_output_str)
            except json.JSONDecodeError as je:
                print(f"JSON 解析失败: {je}")
                print(f"原始输出: {llm_output_str}")
                return []

            # 将 LLM 的字段映射到内部 MagicTaskOutput
            normalized: list[MagicTaskOutput] = []
            for item in parsed_json if isinstance(parsed_json, list) else []:
                name = item.get("task_name") or item.get("name") or ""
                category = (item.get("category") or "General")
                energy_cn = item.get("energy_level")
                energy_en = _map_energy_level_cn_to_en(energy_cn)
                is_urgent = bool(item.get("is_urgent", False))
                
                # 关键修复：严格处理 due_date，如果 AI 返回 null 或缺失，必须保持为 None
                # item.get("due_date") 在键不存在时返回 None，这是正确的
                # 在值为 null 时也会返回 None，这也是正确的
                due_dt = _parse_due_date_maybe_iso(item.get("due_date"))  # 可能是 None，这是正确的

                try:
                    normalized.append(
                        MagicTaskOutput(
                            name=name,
                            category=category,
                            energy_level=energy_en,
                            is_urgent=is_urgent,
                            due_date=due_dt,  # None 值会被正确传递，绝不自动填充
                        )
                    )
                except ValidationError as ve:
                    print(f"MagicTaskOutput 验证失败: {ve}")

            # 使用 Pydantic 列表适配器最终验证
            try:
                return TaskOutputListAdapter.validate_python([t.model_dump() for t in normalized])
            except ValidationError as e:
                print(f"任务列表验证失败: {e}")
                return []

    except httpx.RequestError as e:
        print(f"调用 DeepSeek API 失败: {e}")
        return []
    except Exception as e:
        print(f"解析 LLM 响应时发生未知错误: {e}")
        return []


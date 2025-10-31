from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import database, models
from ..services import llm


router = APIRouter(tags=["Magic"]) 


@router.post("/api/process-task", response_model=list[models.TaskRead])
async def process_text_and_create_tasks(
    input_data: models.MagicTextInput,
    db: Session = Depends(database.get_db),
):
    parsed_tasks = await llm.parse_text_with_deepseek(input_data.text)
    if not parsed_tasks:
        return []

    new_tasks_db: list[database.Task] = []
    for task_data in parsed_tasks:
        # 将 Pydantic 模型转换为字典
        task_dict = task_data.model_dump()
        
        # 关键修复：确保 due_date 字段严格遵循"无指定即为 None"的原则
        # 直接从模型获取 due_date，如果为 None 则明确设置为 None，绝不自动填充
        task_dict['due_date'] = task_data.due_date  # 可能是 None，这是正确的
        
        # 创建新的 SQLAlchemy Task 实例
        new_task = database.Task(**task_dict)
        db.add(new_task)
        new_tasks_db.append(new_task)

    try:
        db.commit()
        for task in new_tasks_db:
            db.refresh(task)
        return new_tasks_db
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"批量写入任务失败: {e}")



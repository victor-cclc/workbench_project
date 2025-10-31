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
        # 使用 .model_dump() 并排除 None 值，以便数据库使用默认值
        task_dict = task_data.model_dump(exclude_unset=True)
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



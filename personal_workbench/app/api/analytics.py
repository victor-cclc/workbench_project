from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, String
from datetime import datetime
from app import database, models
from app.database import get_db
from app.schemas import AnalyticsSummary

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/summary/", response_model=AnalyticsSummary)
def get_analytics_summary(db: Session = Depends(get_db)):
    # 1. 统计已完成任务
    total_tasks_completed = db.query(database.Task).filter(database.Task.is_completed == True).count()

    # 2. 统计已记录的工作会话 
    total_sessions_logged = db.query(database.WorkSessions).count() 

    # 3. 统计总专注时长 (使用 SQLite 的 julianday 函数)
    # [V2.1 架构注意] 此查询专门针对 SQLite 优化
    
    # 确保 end_time 和 start_time 存在
    valid_sessions = db.query(
        database.WorkSessions.session_start,
        database.WorkSessions.session_end
    ).filter(
        database.WorkSessions.session_end.is_not(None),
        database.WorkSessions.session_start.is_not(None)
    ).all()

    total_duration_seconds = 0
    for session in valid_sessions:
        # Pydantic/SQLAlchemy 可能返回 datetime 对象
        duration = session.session_end - session.session_start
        total_duration_seconds += duration.total_seconds()

    total_focus_time_minutes = round(total_duration_seconds / 60, 2)

    # 4. 返回结果
    return AnalyticsSummary(
        total_tasks_completed=total_tasks_completed,
        total_sessions_logged=total_sessions_logged,
        total_focus_time_minutes=total_focus_time_minutes
    )


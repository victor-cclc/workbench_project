from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import database, models
from app.schemas import LogsCreate, LogsRead

router = APIRouter(prefix="/api/logs", tags=["Logs"])

@router.get("/", response_model=List[LogsRead])
def read_logs(db: Session = Depends(get_db)):
    # 按创建时间倒序返回复盘记录
    logs = db.query(database.Log).order_by(database.Log.created_at.desc()).all()
    return logs

@router.post("/", response_model=LogsRead)
def create_log(log: LogsCreate, db: Session = Depends(get_db)):
    db_log = database.Log(**log.model_dump())
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log


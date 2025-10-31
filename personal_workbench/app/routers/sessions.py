from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from .. import database, models


router = APIRouter(prefix="/api/sessions", tags=["Sessions"])


@router.post("/start", response_model=models.WorkSessionsRead)
def session_start(db: Session = Depends(database.get_db)):
    """
    [V2.1] 开始一个新的工作会话
    """
    try:
        print("[1/3] Executing V-A.2.8 of start_session.")
        orphaned_sessions = db.query(database.WorkSessions).filter(database.WorkSessions.session_end == None).all()
        for session in orphaned_sessions:
            session.session_end = session.session_start
            db.add(session)
        
        new_session = database.WorkSessions(session_start=datetime.utcnow())
        print(f"[2/3] New session object created. Start time IS: {new_session.session_start}")
        db.add(new_session)
        db.commit()
        print("[3/3] Commit successful.")
        db.refresh(new_session)
        return new_session
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error starting session: {str(e)}")


@router.post("/stop")
def session_stop(db: Session = Depends(database.get_db)):
    """
    [V2.1] 停止当前活动的工作会话
    """
    try:
        latest_session = db.query(database.WorkSessions).filter(database.WorkSessions.session_end == None).order_by(database.WorkSessions.session_start.desc()).first()
        if latest_session:
            latest_session.session_end = datetime.utcnow()
            db.add(latest_session)
            db.commit()
            return {"message": "Session stopped successfully."}
        return {"message": "No active session found to stop."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error stopping session: {str(e)}")


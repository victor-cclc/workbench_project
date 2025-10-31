from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app import database, models


router = APIRouter(prefix="/api/logs", tags=["Logs"])


@router.post("/", response_model=models.LogRead, status_code=status.HTTP_201_CREATED)
def create_log(log_data: models.LogCreate, db: Session = Depends(database.get_db)):
    try:
        new_log = database.Log(**log_data.model_dump())
        db.add(new_log)
        db.commit()
        db.refresh(new_log)
        return new_log
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating log: {str(e)}"
        )



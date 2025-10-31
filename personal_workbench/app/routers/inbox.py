from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app import database, models


router = APIRouter(prefix="/api/inbox", tags=["Inbox"])


@router.get("/", response_model=List[models.InboxRead])
def get_inbox_items(db: Session = Depends(database.get_db)):
    """
    [V2.1 补齐] 获取所有未处理的灵感条目。
    """
    items = db.query(database.Inbox).order_by(database.Inbox.created_at.desc()).all()
    return items


@router.post("/", response_model=models.InboxRead, status_code=status.HTTP_201_CREATED)
def create_inbox(inbox_data: models.InboxCreate, db: Session = Depends(database.get_db)):
    try:
        new_item = database.Inbox(**inbox_data.model_dump())
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
        return new_item
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating inbox item: {str(e)}"
        )


@router.delete("/{inbox_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inbox_item(inbox_id: int, db: Session = Depends(database.get_db)):
    """
    [V2.1 补齐] 删除 (处理) 一条灵感。
    """
    item = db.query(database.Inbox).filter(database.Inbox.id == inbox_id).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Inbox item not found")
        
    db.delete(item)
    db.commit()
    return



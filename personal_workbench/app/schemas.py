from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional


# --- Tasks Schemas ---

class TaskCreate(BaseModel):
    name: str
    category: Optional[str] = "General"
    energy_level: Optional[str] = None
    is_urgent: Optional[bool] = None
    due_date: Optional[datetime] = None


class TaskRead(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    energy_level: Optional[str] = None
    is_urgent: Optional[bool] = None
    due_date: Optional[datetime] = None
    is_completed: Optional[bool] = None
    created_at: datetime

    class Config:
        from_attributes = True

class LogsCreate(BaseModel):
    energy_summary: str
    next_day_priority: str

class LogsRead(BaseModel):
    id: int
    energy_summary: str
    next_day_priority: str
    created_at: datetime

    class Config:
        from_attributes = True

class AnalyticsSummary(BaseModel):
    total_tasks_completed: int
    total_sessions_logged: int
    total_focus_time_minutes: float

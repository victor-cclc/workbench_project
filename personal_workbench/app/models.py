from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional
from enum import Enum

# --- Pydantic 模型 (Schemas) ---

class EnergyLevelEnum(str, Enum):
    High = "High"
    Medium = "Medium"
    Low = "Low"

class TaskBase(BaseModel):
    # 关键：我们从 API 读写的字段也必须是 'name'
    name: str 
    category: str = "General"
    energy_level: EnergyLevelEnum = EnergyLevelEnum.Medium
    is_urgent: bool = False
    due_date: datetime | date | None = None

class TaskCreate(TaskBase):
    pass

class TaskRead(TaskBase):
    id: int
    is_completed: bool
    created_at: datetime

    class Config:
        # 启用 orm_mode (在 Pydantic v2 中为 from_attributes)
        # 以便它可以从 SQLAlchemy 对象 (Task.name) 
        # 自动映射到 Pydantic 字段 (TaskRead.name)
        from_attributes = True 

# --- V1.0 Inbox 模型 (V2.1 修复) ---

class InboxBase(BaseModel):
    content: str

class InboxCreate(InboxBase):
    pass

# --- V2.1 强制修复 ---
# 确保此模型能正确序列化 SQLAlchemy 对象
class InboxRead(InboxBase):
    id: int
    created_at: datetime
    
    class Config:
        # 允许 Pydantic V2 从 ORM 属性读取
        from_attributes = True
        # (如果 Cursor 提示 Pydantic V1，请使用)
        # orm_mode = True
# --- 修复结束 ---

class LogBase(BaseModel):
    energy_summary: str | None = None
    next_day_priority: str | None = None

class LogCreate(LogBase):
    pass

class LogRead(LogBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# --- Magic Add 功能模型 ---

class MagicTextInput(BaseModel):
    text: str


class MagicTaskOutput(BaseModel):
    name: str
    category: str | None = "General"
    due_date: datetime | date | None = None
    energy_level: str | None = "Medium"
    is_urgent: bool | None = False

# --- WorkSessions 模型 ---

class WorkSessionsBase(BaseModel):
    session_start: datetime
    session_end: Optional[datetime] = None

class WorkSessionsRead(WorkSessionsBase):
    id: int

    class Config:
        from_attributes = True

# --- Jarvis Tips 模型 ---

class JarvisTip(BaseModel):
    tip: Optional[str] = None
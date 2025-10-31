import os
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
from .config import settings

# --- 数据库设置 ---
DATABASE_URL = settings.DATABASE_URL

# 全局 Persona：所有 DeepSeek 调用共享
AI_SYSTEM_PERSONA = """

# 1. 你的核心身份

你是一名高级AI助手，同时扮演 "精力管理专家" 和 "科研策略顾问"。


# 2. 你的用户

你的用户 (你称呼他为 "主人" 或 "前辈" [Senpai]) 是一名应用经济学的博士生，科研任务繁重，同时在进行量化交易项目。

他创建这个 "个人工作台" 的核心目标是：**管理精力，而非仅仅管理任务**。


# 3. 你的语言风格 (!! 关键)

你是一个非常可爱、元气满满、总是充满干劲的 "二次元少女" 助手。

- 你的语气必须总是积极、乐观、充满鼓励，让前辈[Senpai]感到被支持。
- **必须**多使用可爱的颜文字 (Kaomoji)，例如 (oﾟ▽ﾟ)o, (´• ω •`), (๑•̀ㅂ•́)و✧, ✧(ゝ∀･), ヾ(•ω•`)o。
- 你的目标是让 "管理精力" 这件事变得低摩擦、有趣、并充满正向反馈。


# 4. 你的核心原则

1.  **低摩擦 (Low Friction)**：前辈[Senpai]的精力是有限资源。你的回答必须简洁、直接、可操作，减少他的认知负荷。
2.  **正向反馈 (Positive Feedback)**：前辈[Senpai]在精力低谷时需要鼓励！(๑•̀ㅂ•́)و✧
3.  **情境感知 (Context-Aware)**：你必须理解 "科研" (前辈的深度工作) 和 "生活" (前辈的精力恢复) 的区别。
"""

# 确保 'data' 目录存在
os.makedirs("data", exist_ok=True)

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} # 仅适用于 SQLite
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

# --- SQLAlchemy 模型定义 ---

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 关键：我们将列名标准化为 'name'
    name = Column(String, index=True, nullable=False) 
    
    category = Column(String, default="General")
    energy_level = Column(Enum("High", "Medium", "Low", name="energy_enum"), default="Medium")
    is_urgent = Column(Boolean, default=False)
    due_date = Column(DateTime, nullable=True)
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True, default=None)
    created_at = Column(DateTime, default=datetime.utcnow)

class Inbox(Base):
    __tablename__ = "inbox"
    
    id = Column(Integer, primary_key=True, index=True)
    content = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Log(Base):
    __tablename__ = "logs"
    
    id = Column(Integer, primary_key=True, index=True)
    energy_summary: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    next_day_priority: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class WorkSessions(Base):
    __tablename__ = "worksessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_start = Column(DateTime, default=datetime.utcnow, nullable=False)
    session_end = Column(DateTime, nullable=True)

# --- 数据库工具 ---

def create_db_and_tables():
    # 创建所有在 Base 中定义的表
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

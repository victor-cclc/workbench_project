from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import engine, Base, get_db
from app import database

# --- V2.2 确认导入 ---
from app.api import logs, analytics

# --- V2.1 模块 (修复丢失的路由) ---
from app.routers import sessions, jarvis

# --- V1.0 / V2.0 模块 ---
from app.routers import tasks, inbox, magic
from app.routers import strategy
from app.routers import extensions

from app import models

app = FastAPI(title="Personal Workbench", version="1.0.0")

# V2.1 架构修复：添加 CORS 中间件
# 允许 V2.1 的新页面 (review.html, analytics.html) 与 API 通信
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 简单起见，允许所有来源
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有方法 (GET, POST, DELETE)
    allow_headers=["*"],  # 允许所有头部
)

@app.on_event("startup")
async def on_startup():
    """启动时创建数据库表"""
    Base.metadata.create_all(bind=engine)

# --- 注册所有路由 ---

# V1.0 / V2.0 核心路由
app.include_router(tasks.router, prefix="/api")
app.include_router(inbox.router)  # inbox.py 中已设置 prefix="/api/inbox"

# V1.0 魔法添加 (修复 405)
app.include_router(magic.router)

# V2.1 静默贾维斯 (修复 404 和 405)
app.include_router(sessions.router)
app.include_router(jarvis.router)

# V2.2 新增模块
app.include_router(logs.router)
app.include_router(analytics.router)
app.include_router(strategy.router)
app.include_router(extensions.router)

# --- 注册结束 ---

# 挂载静态文件目录
# 备注：这必须在所有 API 路由 (include_router) 之后声明
# 这样 FastAPI 才会优先匹配 /api/tasks，
# 然后才把其他所有请求（如 / 或 /js/main.js）交给静态文件处理器。
app.mount("/", StaticFiles(directory="frontend", html=True), name="static")

@app.get("/api/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "message": "Personal Workbench is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

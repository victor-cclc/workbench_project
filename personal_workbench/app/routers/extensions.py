from fastapi import APIRouter


router = APIRouter(prefix="/api/extensions", tags=["Extensions"])


@router.get("/backtest-status")
async def get_backtest_status():
    # TODO: 未来这里将实现运行 python 脚本或查询 PG 数据库的逻辑
    return {
        "status": "idle",
        "message": "PostgreSQL 回测数据库 'prod_v3' 处于空闲状态。",
        "last_run": "2025-10-30T10:00:00Z",
    }



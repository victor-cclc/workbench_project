# --- 个人工作台：项目状态备忘录 (V2.3) ---

## 1. 关键架构约束 (血泪教训)

- **数据库 (SQLite)**: 必须全局使用 **Naive UTC** (`datetime.utcnow()`)。SQLite 不支持带时区的 datetime，使用 `timezone.utc` 会导致 AWARE vs NAIVE 崩溃。
- **前端 (JS/CSS)**: 调试前端时务必在浏览器 F12 -> Network -> 勾选 "Disable cache"，否则会命中浏览器缓存 (`304 Not Modified`)。
- **Pydantic 序列化**: 所有用于 读取 SQLAlchemy 对象 的 Pydantic 模型必须包含 `class Config: from_attributes = True`。当前已在 `TaskRead`、`InboxRead`、`LogRead`、`WorkSessionsRead` 等模型中落实。
- **FastAPI 路由**: 路由对尾部斜杠敏感，前端 `fetch` 必须与后端声明路径完全一致（例如后端 `@router.get("/")`，前端应请求以 `/` 结尾）。
- **API 过滤**: `GET /api/tasks/` 仅返回 `is_completed == False` 的任务。

## 2. 核心文件结构

- `personal_workbench/app/main.py`
- `personal_workbench/app/database.py`
- `personal_workbench/app/routers/`
- 前端静态资源目录：`personal_workbench/frontend/`（已挂载为站点根 `/`）
- 附加静态：`static/`（例如 `static/js/analytics.js`）

## 3. 数据库模型 (来自 personal_workbench/app/database.py)

- `Task`
- `Inbox`
- `Log`
- `WorkSessions`

## 4. 核心 API 终结点 (来自 personal_workbench/app/routers 与 app/api 并在 `main.py` 中注册)

### /api/tasks
- `GET /`：只获取未完成的任务。
- `POST /`：创建新任务。
- `GET /ai-focus`：(V2.1) 获取 AI 焦点任务（返回 HTML 片段）。
- `PUT /{task_id}/toggle`：切换任务完成状态。
- `DELETE /{task_id}`：(V2.3) 永久删除任务。

### /api/sessions
- `POST /start`：(V2.1) 静默启动会话。
- `POST /stop`：(V2.1) 静默停止会话。

### /api/jarvis
- `GET /tips`：(V2.1) 获取静默 AI 贴士。

### /api/inbox
- `GET /`：(V2.1) 获取所有灵感。
- `POST /`：(V1.0) 添加新灵感。
- `DELETE /{inbox_id}`：(V2.1) 删除灵感。

### /api/logs
- `GET /`：获取复盘列表（按创建时间倒序）。
- `POST /`：(V1.0) 添加新复盘。

### /api/strategy
- `POST /plan-week`：(V2.2) 触发 AI 周规划（返回 JSON 规划）。

## 5. 其他已注册端点（供参考）

- `GET /api/health`：健康检查。
- `/api/analytics/summary/`：分析摘要（`GET`）。
- `/api/extensions/backtest-status`：扩展回测状态（`GET`）。
- `/api/process-task`：Magic 任务解析创建（`POST`）。
- `/notes`：笔记增删改查（`GET/POST/PUT/DELETE`）。

## 6. 前端与静态资源

- 站点根挂载：`app.mount("/", StaticFiles(directory="frontend", html=True), name="static")`。
- 前端入口与页面：`personal_workbench/frontend/index.html`、`review.html`、`analytics.html`。
- 资源：`personal_workbench/frontend/js/*.js`、`personal_workbench/frontend/css/*.css`、以及仓库根下 `static/js/analytics.js`。

> 注：请在调试时关闭浏览器缓存以避免旧资源影响调试结果。

# --- 个人工作台：项目状态备忘录 (V2.3) ---

## 1. 关键架构约束 (血泪教训)

- **数据库 (SQLite)**: 必须全局使用 **Naive UTC** (`datetime.utcnow()`)。SQLite 不支持带时区的 datetime，使用 `timezone.utc` 会导致 AWARE vs NAIVE 崩溃。
- **前端 (JS/CSS)**: 调试前端时务必在浏览器 F12 -> Network 勾选“Disable Cache”，否则会拿到缓存的旧文件 (`304 Not Modified`)。
- **Pydantic 序列化**: 所有用于读取 SQLAlchemy 对象的 Pydantic 模型必须包含 `class Config: from_attributes = True`（例如 `TaskRead`、`InboxRead`、`LogRead`、`WorkSessionsRead`）。
- **FastAPI 路由**: 路由对尾部斜杠敏感。前端 `fetch` 路径需与后端声明的路径 100% 匹配（例如后端 `@router.get("/")` 则前端请求应为 `/api/inbox/`）。
- **API 过滤**: `GET /api/tasks/` 已重构为仅返回 `is_completed == False` 的任务。

## 2. 核心文件结构

```
personal_workbench/
  app/
    main.py
    database.py
    models.py
    schemas.py
    routers/
      tasks.py
      inbox.py
      sessions.py
      jarvis.py
      logs.py
      strategy.py
      magic.py
      extensions.py
  frontend/
    index.html
    review.html
    analytics.html
    js/
      main.js
      review.js
      analytics.js
    css/
      style.css
      custom.css
static/
  js/
    analytics.js
```

说明:
- 应用通过 `app.mount("/", StaticFiles(directory="frontend", html=True), name="static")` 挂载静态站点，目录为 `personal_workbench/frontend`。
- 根目录存在 `static/`（如 `static/js/analytics.js`），但默认服务目录为 `frontend/`。

## 3. 数据库模型 (来自 personal_workbench/app/database.py)

- `Task`
- `Inbox`
- `Log`
- `WorkSessions`

## 4. 核心 API 终结点 (来自 personal_workbench/app/routers/)

所有路由均在 `personal_workbench/app/main.py` 中通过 `app.include_router(...)` 注册：

### /api/tasks

- `GET /`：(已修复) 只获取未完成的任务。
- `POST /`：创建新任务。
- `GET /ai-focus`：(V2.1) 获取 AI 焦点任务（返回 HTML 内容）。
- `PUT /{task_id}/toggle`：(V1.0) 切换任务完成状态。
- `PUT /{task_id}/attributes`：更新任务属性（energy_level / is_urgent / due_date）。
- `DELETE /{task_id}`：(V2.3) 永久删除任务。

实际前缀为 `/api/tasks`（`tasks.py` 使用 `prefix="/tasks"`，并在 `main.py` 以 `prefix="/api"` 挂载）。

### /api/sessions

- `POST /start`：(V2.1) 静默启动会话（自动清理孤儿会话）。
- `POST /stop`：(V2.1) 静默停止会话（若无活动会话则提示）。

### /api/jarvis

- `GET /tips`：(V2.1) 获取静默 AI 贴士。

### /api/inbox

- `GET /`：(V2.1) 获取所有灵感（按创建时间倒序）。
- `POST /`：(V1.0) 添加新灵感。
- `DELETE /{inbox_id}`：(V2.1) 删除灵感。

### /api/logs

- `POST /`：(V1.0) 添加新复盘。
- （待办）`GET /`：尚未实现。

### /api/strategy

- `POST /plan-week`：(V2.2) 触发 AI 周规划（返回策略 JSON，不直接写库）。

### 其他

- `Magic` 路由（无前缀标签）：`POST /api/process-task`（文本解析并建议任务）。
- `Extensions`：`GET /api/extensions/backtest-status`。
- 健康检查：`GET /api/health`。

## 5. 前端说明

- 主站点由 `personal_workbench/frontend/` 提供：`index.html`、`review.html`、`analytics.html` 及对应 `js/`、`css/` 文件。
- 调试时务必禁用缓存；路由尾部斜杠需与后端完全一致（如请求 `/api/inbox/`）。

## 6. Pydantic 与序列化要点

- `TaskRead`、`InboxRead`、`LogRead`、`WorkSessionsRead` 等读取模型均已设置 `from_attributes = True`，确保从 SQLAlchemy 对象到 Pydantic 的映射。
- `LogsCreate`/`LogsRead`、`JarvisTip`、`AnalyticsSummary` 等模型覆盖日志与统计等场景。

## 7. 时区与时间字段

- 数据库层面统一使用 `datetime.utcnow()`（Naive UTC）。
- 任务完成时间 `completed_at`、创建时间 `created_at`、会话 `session_start/session_end` 等字段均按 Naive UTC 存储。

## 8. 运行与静态资源

- FastAPI 应用标题：`Personal Workbench`，版本 `1.0.0`。
- 静态资源通过 `frontend/` 目录挂载，路径 `/`；API 前缀为 `/api/...`。

# --- 个人工作台：项目状态备忘录 (V2.3) ---

> 

## 1. 关键架构约束 (血泪教训)

> 

* **数据库 (SQLite)：** 必须全局使用 **Naive UTC** (`datetime.utcnow()`)。SQLite 不支持带时区的 datetime，使用 `timezone.utc` 会导致 AWARE vs NAIVE 崩溃。
* **前端 (JS/CSS)：** 调试前端必须在浏览器 DevTools 的 Network 里启用“Disable Cache”，否则会命中缓存 (`304 Not Modified`) 导致看到旧文件。
* **Pydantic 序列化：** 所有用于读取 SQLAlchemy 对象的 Pydantic 模型（如 `TaskRead`、`InboxRead`、`LogRead`、`WorkSessionsRead`）必须包含 `class Config: from_attributes = True`。
* **FastAPI 路由：** 尾部斜杠敏感。前端 `fetch` 必须与后端的 `@router.get("/")` 路径 100% 一致（例如 `/api/inbox/`）。
* **API 过滤：** `GET /api/tasks/`（主列表）仅返回 `is_completed == False` 的任务（后端已实现按未完成筛选）。


## 2. 核心文件结构

```
personal_workbench/app/main.py
personal_workbench/app/database.py
personal_workbench/app/routers/
personal_workbench/frontend/  (已挂载为静态目录)
static/  (额外静态资源目录：static/js/analytics.js)
```


## 3. 数据库模型 (来自 app/database.py)

```
Task
Inbox
Log
WorkSessions
```


## 4. 核心 API 终结点 (来自 app/routers/)

### /api/tasks

- **GET /**: 只获取未完成的任务（按 `created_at` 倒序）。
- **POST /**: 创建新任务。
- **GET /ai-focus**: 获取 AI 焦点任务（返回 HTML 片段）。
- **DELETE /{task_id}**: (V2.2) 永久删除任务。
- **PUT /{task_id}/toggle**: (V1.0) 切换任务完成状态（并写入/清空 `completed_at`）。

实现位置：`personal_workbench/app/routers/tasks.py`


### /api/sessions

- **POST /start**: (V2.1) 静默启动会话（自动处理孤儿会话）。
- **POST /stop**: (V2.1) 静默停止会话（关闭最近未结束会话）。

实现位置：`personal_workbench/app/routers/sessions.py`


### /api/jarvis

- **GET /tips**: (V2.1) 获取静默 AI 贴士（DeepSeek 接入）。

实现位置：`personal_workbench/app/routers/jarvis.py`


### /api/inbox

- **GET /**: (V2.1) 获取所有灵感（按 `created_at` 倒序）。
- **POST /**: (V1.0) 添加新灵感。
- **DELETE /{inbox_id}**: (V2.1) 删除灵感。

实现位置：`personal_workbench/app/routers/inbox.py`


### /api/logs

- **POST /**: (V1.0) 添加新复盘。
- （待办：GET / 尚未实现）

实现位置：`personal_workbench/app/routers/logs.py`


### /api/strategy

- **POST /plan-week**: (V2.2) 触发 AI 周规划（返回 5 天 JSON 规划）。

实现位置：`personal_workbench/app/routers/strategy.py`


## 5. 应用装配与静态资源

- 应用入口：`personal_workbench/app/main.py`
- 路由注册：`app.include_router(...)` 已注册 `tasks/inbox/magic/sessions/jarvis/logs/analytics/strategy/extensions` 等模块；主要业务路由如上所列。
- 静态目录：`app.mount("/", StaticFiles(directory="frontend", html=True), name="static")` 将 `personal_workbench/frontend/` 挂载为站点根。
- 额外静态：仓库根的 `static/js/analytics.js` 可用于外部静态用途。
- 健康检查：`GET /api/health` 返回运行状态。


## 6. 前后端开发提示

- 前端调试强制“Disable Cache”，以免旧版 `js/css/html` 缓存干扰。
- 请求路径务必与后端前缀一致：`/api`、`/api/inbox/` 等尾斜杠。
- 与数据库时间相关的写入统一使用 `datetime.utcnow()` 保持 Naive UTC，一致性最重要。
- Pydantic V2 使用 `from_attributes = True` 读取 ORM 对象；如提示为 V1，可退回 `orm_mode = True`。

# --- 个人工作台：项目状态备忘录 (V2.3) ---

1. 关键架构约束 (血泪教训)

   - 数据库 (SQLite)：必须全局使用 Naive UTC (`datetime.utcnow()`)。SQLite 不支持带时区的 datetime，使用 `timezone.utc` 会导致 AWARE vs NAIVE 崩溃。
   - 前端 (JS/CSS)：调试前端必须在 F12 -> Network 勾选 "Disable Cache"，否则浏览器可能提供过期的 (304 Not Modified) 文件。
   - Pydantic 序列化：所有用于读取 SQLAlchemy 对象的 Pydantic 模型必须包含 `class Config: from_attributes = True`。当前 `TaskRead`/`InboxRead`/`LogRead`/`WorkSessionsRead` 已设置。
   - FastAPI 路由：对尾部斜杠敏感，前端 `fetch` 路径需与后端完全一致（例如 `GET /api/tasks/` vs `GET /api/tasks`）。
   - API 过滤：`GET /api/tasks/` 仅返回 `is_completed == False` 的任务。

2. 核心文件结构

   - `personal_workbench/app/main.py` (FastAPI 入口；注册路由与 CORS；挂载静态资源)
   - `personal_workbench/app/database.py` (SQLAlchemy 引擎/会话与模型定义；`get_db`/`create_db_and_tables`)
   - `personal_workbench/app/routers/` (业务路由：`tasks.py`/`inbox.py`/`sessions.py`/`jarvis.py`/`strategy.py`/`extensions.py`/`magic.py`)
   - `personal_workbench/app/api/` (子分组：`logs.py`/`analytics.py`)
   - `personal_workbench/app/models.py`、`personal_workbench/app/schemas.py` (Pydantic 模型)
   - 前端目录：`personal_workbench/frontend/` (HTML/CSS/JS)，由 `app.mount("/", StaticFiles(...))` 提供
   - 其他静态：项目根 `static/js/analytics.js` 也存在（未通过 `main.py` 挂载）

3. 数据库模型 (来自 `personal_workbench/app/database.py`)

   - `Task`
   - `Inbox`
   - `Log`
   - `WorkSessions`

4. 核心 API 终结点 (来自已注册路由)

   说明：以下均由 `personal_workbench/app/main.py` 中 `app.include_router(...)` 注册；完整路径以前缀与各路由文件为准。

   - `/api/tasks`
     - `GET /`：只获取未完成的任务。（`is_completed == False`）
     - `POST /`：创建新任务。
     - `GET /ai-focus` (V2.2)：获取 AI 焦点任务。
     - `DELETE /{task_id}` (V2.2)：永久删除任务。
     - `PUT /{task_id}/toggle` (V1.0)：切换任务完成状态。

   - `/api/sessions`
     - `POST /start` (V2.1)：静默启动会话。
     - `POST /stop` (V2.1)：静默停止会话。

   - `/api/jarvis`
     - `GET /tips` (V2.1)：获取静默 AI 贴士。

   - `/api/inbox`
     - `GET /` (V2.1)：获取所有灵感。
     - `POST /` (V1.0)：添加新灵感。
     - `DELETE /{inbox_id}` (V2.1)：删除灵感。

   - `/api/logs`
     - `POST /` (V1.0)：添加新复盘。（来自 `app/api/logs.py`，当前未注册 GET）
     - （说明）`app/routers/logs.py` 中的 `GET /` 与 `POST /` 未在 `main.py` 注册，因此不生效。

   - `/api/analytics`
     - `GET /summary/` (V2.1)：获取分析汇总（完成任务数/会话数/专注分钟数）。

   - `/api/strategy`
     - `POST /plan-week` (V2.2)：触发 AI 周规划。

   - `/api/extensions`
     - `GET /backtest-status`：获取外部扩展的回测状态（占位实现）。

   - 其他：
     - `POST /api/process-task`：解析文本并批量创建任务（来自 `routers/magic.py`）。
     - `GET /api/health`：健康检查（由 `main.py` 直接声明）。

5. 前后端对齐要点

   - 静态站点由 `personal_workbench/frontend/` 提供（主页、review、analytics 等），与后端 API 共存。
   - 与 `/api/*` 路径不冲突；确保前端请求路径与路由尾部斜杠保持一致。
   - 任务字段名统一为 `name`（数据库与 Pydantic 一致）。

6. 健康检查与运维

   - `GET /api/health`：健康检查。
   - 数据文件：`personal_workbench/data/workbench.db`（SQLite）。



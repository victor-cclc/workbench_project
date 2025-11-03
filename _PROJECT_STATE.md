# --- 个人工作台：项目状态备忘录 (V2.3) ---

## 1. 关键架构约束 (血泪教训)

* **数据库 (SQLite)：** 必须全局使用 **Naive UTC** (`datetime.utcnow()`)。SQLite 不支持带时区的 datetime，使用 `timezone.utc` 会导致 AWARE vs NAIVE 崩溃。

* **前端 (JS/CSS)：** 必须使用 F12 -> Network -> "Disable Cache" 来调试前端，否则浏览器会提供过期的 (`304 Not Modified`) 文件。

* **Pydantic 序列化：** 所有用于 *读取* SQLAlchemy 对象的 Pydantic 模型 (如 `TaskRead`、`InboxRead`、`LogRead`、`WorkSessionsRead`、`LogsRead`) 必须包含 `class Config: from_attributes = True`。

* **FastAPI 路由：** 路由对尾部斜杠敏感。前端 `fetch` 必须 100% 匹配后端的 `@router.get("/")` 路径 (例如 `/api/inbox/`)。

* **API 过滤：** `GET /api/tasks/` (主列表) 已被重构，*只*返回 `is_completed == False` 的任务。

## 2. 核心文件结构

```
personal_workbench/
  app/
    main.py                    # FastAPI 应用入口，路由注册，静态文件挂载
    database.py                # SQLAlchemy 引擎/会话，数据库模型定义，AI_SYSTEM_PERSONA
    models.py                  # Pydantic 模型 (TaskCreate, TaskRead, InboxCreate, InboxRead, LogCreate, LogRead, WorkSessionsRead, JarvisTip, MagicTextInput, MagicTaskOutput)
    schemas.py                 # 额外的 Pydantic schemas (TaskCreate, TaskRead, LogsCreate, LogsRead, AnalyticsSummary)
    config.py                  # 配置管理 (从根目录 config.py 读取)
    routers/
      tasks.py                 # 任务路由 (/api/tasks)
      inbox.py                 # 灵感路由 (/api/inbox)
      sessions.py              # 工作会话路由 (/api/sessions)
      jarvis.py                # AI 贴士路由 (/api/jarvis)
      strategy.py              # 周规划路由 (/api/strategy)
      magic.py                 # Magic 任务解析 (/api/process-task)
      extensions.py            # 扩展路由 (/api/extensions)
      logs.py                  # 复盘路由 (在 routers/，但未在 main.py 注册)
      notes.py                 # 笔记路由 (存在但未在 main.py 注册，依赖不存在的 Note 模型)
    api/
      logs.py                  # 复盘路由 (/api/logs) - 实际使用的版本
      analytics.py             # 分析路由 (/api/analytics)
    services/
      llm.py                   # LLM 服务 (DeepSeek 调用，parse_text_with_deepseek)
  frontend/
    index.html                 # 主页面
    review.html                # 复盘页面
    analytics.html             # 分析页面
    js/
      main.js                  # 主页面脚本
      review.js                # 复盘页面脚本
      analytics.js             # 分析页面脚本
    css/
      style.css                # 主样式
      custom.css               # 自定义样式
static/
  js/
    analytics.js               # 额外的静态 JS (未通过 main.py 挂载)
data/
  workbench.db                 # SQLite 数据库文件
```

说明：
- 应用通过 `app.mount("/", StaticFiles(directory="frontend", html=True), name="static")` 挂载静态站点，目录为 `personal_workbench/frontend`。
- API 路由前缀统一为 `/api/...`。
- 根目录存在 `static/` 目录，但默认服务目录为 `frontend/`。

## 3. 数据库模型 (来自 `personal_workbench/app/database.py`)

### Task
- `id` (Integer, primary_key)
- `name` (String, nullable=False) - **关键：字段名统一为 'name'**
- `category` (String, default="General")
- `energy_level` (Enum: "High", "Medium", "Low", default="Medium")
- `is_urgent` (Boolean, default=False)
- `due_date` (DateTime, nullable=True)
- `is_completed` (Boolean, default=False)
- `completed_at` (DateTime, nullable=True)
- `created_at` (DateTime, default=datetime.utcnow) - **使用 Naive UTC**

### Inbox
- `id` (Integer, primary_key)
- `content` (String, nullable=False)
- `created_at` (DateTime, default=datetime.utcnow) - **使用 Naive UTC**

### Log
- `id` (Integer, primary_key)
- `energy_summary` (String, nullable=True)
- `next_day_priority` (String, nullable=True)
- `created_at` (DateTime, default=datetime.utcnow) - **使用 Naive UTC**

### WorkSessions
- `id` (Integer, primary_key)
- `session_start` (DateTime, nullable=False, default=datetime.utcnow) - **使用 Naive UTC**
- `session_end` (DateTime, nullable=True) - **使用 Naive UTC**

## 4. 核心 API 终结点 (来自 `personal_workbench/app/routers/` 和 `app/api/`)

所有路由均在 `personal_workbench/app/main.py` 中通过 `app.include_router(...)` 注册。

### /api/tasks

实现位置：`personal_workbench/app/routers/tasks.py`

- `GET /`: (已修复) 只获取未完成的任务 (`is_completed == False`)，按 `created_at` 倒序。返回 `List[TaskRead]`。
- `POST /`: 创建新任务。请求体 `TaskCreate`，返回 `TaskRead`。注意：`due_date` 字段如果为 `date` 类型会自动转换为 `datetime`，如果为 `None` 则保持 `None`。
- `GET /ai-focus`: (V2.1) 获取 AI 焦点任务（返回 HTML 片段）。基于已完成和未完成任务，调用 DeepSeek 生成推荐。使用模型 `deepseek-reasoner`。
- `PUT /{task_id}/toggle`: (V1.0) 切换任务完成状态（并写入/清空 `completed_at`）。返回 `TaskRead`。
- `PUT /{task_id}/attributes`: 更新任务属性（`energy_level` / `is_urgent` / `due_date`）。请求体 `TaskAttributesUpdate`，返回 `TaskRead`。
- `DELETE /{task_id}`: (V2.3) 永久删除任务。返回 HTTP 204 No Content。
- `POST /auto-tag`: 自动为未完成且未贴标的任务评估 `energy_level` 与 `is_urgent`（调用 DeepSeek）。使用模型 `deepseek-reasoner`。返回 `{"updated": count}`。

实际路径前缀：`/api/tasks`（`tasks.py` 使用 `prefix="/tasks"`，并在 `main.py` 以 `prefix="/api"` 挂载）。

### /api/sessions

实现位置：`personal_workbench/app/routers/sessions.py`

- `POST /start`: (V2.1) 静默启动会话（自动清理孤儿会话，将未结束的会话的 `session_end` 设为 `session_start`）。返回 `WorkSessionsRead`。
- `POST /stop`: (V2.1) 静默停止会话（关闭最近未结束会话，若无活动会话则提示）。返回 `{"message": "..."}`。

### /api/jarvis

实现位置：`personal_workbench/app/routers/jarvis.py`

- `GET /tips`: (V2.1) 获取静默 AI 贴士（调用 DeepSeek，使用 `AI_SYSTEM_PERSONA`）。使用模型 `deepseek-chat`。返回 `JarvisTip`（`tip: Optional[str]`）。

### /api/inbox

实现位置：`personal_workbench/app/routers/inbox.py`

- `GET /`: (V2.1) 获取所有灵感（按 `created_at` 倒序）。返回 `List[InboxRead]`。
- `POST /`: (V1.0) 添加新灵感。请求体 `InboxCreate`，返回 `InboxRead`。
- `DELETE /{inbox_id}`: (V2.1) 删除灵感。返回 HTTP 204 No Content。

### /api/logs

实现位置：`personal_workbench/app/api/logs.py`（注意：`routers/logs.py` 存在但未在 `main.py` 中注册，因此不生效）

- `GET /`: 获取复盘列表（按 `created_at` 倒序）。返回 `List[LogsRead]`。
- `POST /`: (V1.0) 添加新复盘。请求体 `LogsCreate`（字段必填：`energy_summary`, `next_day_priority`），返回 `LogsRead`。

### /api/strategy

实现位置：`personal_workbench/app/routers/strategy.py`

- `POST /plan-week`: (V2.2) 触发 AI 周规划（返回 5 天 JSON 规划，不直接写库）。使用模型 `deepseek-reasoner`。返回包含 `thinking_process`, `week_theme`, `strategy_summary`, `daily_plan` 的 JSON 对象。

### /api/analytics

实现位置：`personal_workbench/app/api/analytics.py`

- `GET /summary/`: (V2.1) 获取分析汇总（完成任务数/会话数/专注分钟数）。返回 `AnalyticsSummary`。

### /api/extensions

实现位置：`personal_workbench/app/routers/extensions.py`

- `GET /backtest-status`: 获取外部扩展的回测状态（占位实现）。返回包含 `status`, `message`, `last_run` 的 JSON 对象。

### 其他

- `POST /api/process-task`: Magic 任务解析创建（实现位置：`personal_workbench/app/routers/magic.py`，调用 `services/llm.py` 的 `parse_text_with_deepseek` 解析文本并批量创建任务）。使用模型 `deepseek-reasoner` (在 llm.py 中配置为 `"reasoner"`)。请求体 `MagicTextInput`，返回 `List[TaskRead]`。
- `GET /api/health`: 健康检查（在 `main.py` 中直接声明）。返回 `{"status": "healthy", "message": "Personal Workbench is running"}`。

### 未注册的路由

- `routers/notes.py`: 定义了笔记增删改查路由 (`GET/POST/PUT/DELETE /notes`)，但**未在 `main.py` 中注册**，因此不生效。该路由依赖 `Note` 模型，但 `database.py` 中未定义该模型。此外，`models.py` 中未定义 `NoteCreate`, `NoteUpdate`, `NoteResponse` 模型。

## 5. Pydantic 模型 (来自 `personal_workbench/app/models.py` 和 `app/schemas.py`)

### 任务模型

- `TaskBase`: 基础任务模型（`name`, `category`, `energy_level`, `is_urgent`, `due_date`）。
- `TaskCreate`: 创建任务模型（继承自 `TaskBase`，来自 `models.py`）。
- `TaskRead`: 读取任务模型（包含 `id`, `name`, `category`, `energy_level`, `is_urgent`, `due_date`, `is_completed`, `created_at`，**已设置 `from_attributes = True`**）。在 `models.py` 和 `schemas.py` 中都有定义，实际使用 `schemas.py` 中的版本。

注意：`schemas.py` 中的 `TaskRead` 和 `models.py` 中的略有不同，实际路由使用 `schemas.TaskRead`。

### 灵感模型

- `InboxBase`: 基础灵感模型（`content`）。
- `InboxCreate`: 创建灵感模型（继承自 `InboxBase`）。
- `InboxRead`: 读取灵感模型（包含 `id`, `content`, `created_at`，**已设置 `from_attributes = True`**）。

### 复盘模型

- `LogBase`: 基础复盘模型（`energy_summary`, `next_day_priority`，均可为 `None`）。
- `LogCreate`: 创建复盘模型（来自 `models.py`，继承自 `LogBase`，字段可为 `None`）。
- `LogRead`: 读取复盘模型（来自 `models.py`，包含 `id`, `energy_summary`, `next_day_priority`, `created_at`，**已设置 `from_attributes = True`**）。
- `LogsCreate`: 创建复盘模型（来自 `schemas.py`，字段必填：`energy_summary: str`, `next_day_priority: str`）。
- `LogsRead`: 读取复盘模型（来自 `schemas.py`，包含 `id`, `energy_summary`, `next_day_priority`, `created_at`，**已设置 `from_attributes = True`**）。

注意：`/api/logs` 路由使用 `schemas.py` 中的 `LogsCreate` 和 `LogsRead`（字段必填），而非 `models.py` 中的 `LogCreate` 和 `LogRead`（字段可为 `None`）。

### 会话模型

- `WorkSessionsBase`: 基础会话模型（`session_start`, `session_end`）。
- `WorkSessionsRead`: 读取会话模型（包含 `id`, `session_start`, `session_end`，**已设置 `from_attributes = True`**）。

### 其他模型

- `JarvisTip`: AI 贴士模型（`tip: Optional[str]`）。
- `AnalyticsSummary`: 分析汇总模型（来自 `schemas.py`，包含 `total_tasks_completed: int`, `total_sessions_logged: int`, `total_focus_time_minutes: float`）。
- `MagicTextInput`: Magic 文本输入模型（`text: str`）。
- `MagicTaskOutput`: Magic 任务输出模型（`name: str`, `category: Optional[str]`, `due_date: Optional[datetime | date]`, `energy_level: Optional[str]`, `is_urgent: Optional[bool]`）。

### 内部模型（仅用于路由）

- `TaskAttributesUpdate`: 任务属性更新模型（来自 `tasks.py`，`energy_level: Optional[str]`, `is_urgent: Optional[bool]`, `due_date: Optional[datetime]`）。

## 6. 前端与静态资源

- 站点根挂载：`app.mount("/", StaticFiles(directory="frontend", html=True), name="static")`，目录为 `personal_workbench/frontend`。
- 前端入口与页面：`personal_workbench/frontend/index.html`、`review.html`、`analytics.html`。
- 资源：`personal_workbench/frontend/js/*.js`、`personal_workbench/frontend/css/*.css`。
- 额外静态：仓库根下 `static/js/analytics.js`（未通过 `main.py` 挂载）。

> 注：请在调试时关闭浏览器缓存以避免旧资源影响调试结果。

## 7. AI 集成

### DeepSeek API 调用

- **系统 Persona**: 定义在 `database.py` 中的 `AI_SYSTEM_PERSONA`，用于所有 DeepSeek 调用。
- **API 密钥**: 通过 `app/config.py` 中的 `settings.DEEPSEEK_API_KEY` 配置（从根目录 `config.py` 读取）。
- **使用的模型**:
  - `deepseek-reasoner`: 用于 `/api/tasks/ai-focus`、`/api/tasks/auto-tag`、`/api/strategy/plan-week`、`/api/process-task` (在 `llm.py` 中配置为 `"reasoner"`)。
  - `deepseek-chat`: 用于 `/api/jarvis/tips`。
- **可配置 Prompt**:
  - `MAGIC_ADD_PROMPT`: Magic 添加功能的 Prompt（从根目录 `config.py` 读取，可选）。
  - `JARVIS_TIPS_PROMPT`: Jarvis 贴士的 Prompt（从根目录 `config.py` 读取，可选）。
  - `STRATEGY_PLAN_WEEK_PROMPT`: 周规划的 Prompt（从根目录 `config.py` 读取，可选）。

### LLM 服务

- `services/llm.py` 中的 `parse_text_with_deepseek()` 函数用于 Magic 添加功能，将自然语言文本解析为结构化任务列表。

## 8. 运行与部署

- FastAPI 应用标题：`Personal Workbench`，版本 `1.0.0`。
- 静态资源通过 `frontend/` 目录挂载，路径 `/`；API 前缀为 `/api/...`。
- CORS 中间件：允许所有来源 (`allow_origins=["*"]`)，用于支持前端页面与 API 通信。
- 数据库文件：`personal_workbench/data/workbench.db`（SQLite）。
- 启动时自动创建数据库表：`Base.metadata.create_all(bind=engine)`（在 `on_startup` 事件中）。
- 配置管理：`app/config.py` 从根目录 `config.py` 读取配置，如果不存在则使用默认值或抛出异常（针对 `DEEPSEEK_API_KEY`）。

## 9. 注意事项

- **时区处理**: 数据库层面统一使用 `datetime.utcnow()`（Naive UTC）。所有时间字段（`created_at`、`completed_at`、`session_start`、`session_end`）均按 Naive UTC 存储。
- **路由注册顺序**: `main.py` 中先注册 API 路由，最后挂载静态文件，确保 `/api/*` 路径优先匹配。
- **任务字段名**: 统一使用 `name`（数据库与 Pydantic 一致）。
- **日志路由**: 存在两个 `logs.py` 文件（`routers/logs.py` 和 `api/logs.py`），实际使用的是 `api/logs.py`，包含 `GET /` 和 `POST /` 端点。注意 `api/logs.py` 使用 `LogsCreate` 和 `LogsRead`（字段必填），而 `models.py` 中的 `LogCreate` 和 `LogRead` 字段可为 `None`。
- **任务创建**: `POST /api/tasks/` 和 `POST /api/process-task` 都严格处理 `due_date` 字段：如果为 `None` 或未指定，绝不自动填充默认日期。
- **AI 模型配置**: `llm.py` 中使用 `model: "reasoner"`，实际对应 DeepSeek API 的 `deepseek-reasoner` 模型。

---

*最后更新：基于代码库扫描，确保 100% 反映当前实现状态。*
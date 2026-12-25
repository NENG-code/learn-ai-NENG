# AI TODO LIST

一个使用 FastAPI + SQLite + Vue 3 的待办事项管理系统。适合作为课程作业演示。

## 1. 项目结构

```text
AI-TODO-LIST/
├─ backend/
│  ├─ app/                 # FastAPI 应用、数据模型、数据库和数据校验
│  ├─ tests/               # pytest 自动化接口测试
│  ├─ api_test.py          # requests 真实 HTTP 测试脚本
│  └─ requirements.txt
├─ frontend/
│  ├─ src/                 # Vue 3 页面和样式
│  ├─ package.json
│  └─ vite.config.js
├─ AI_DEVELOPMENT_LOG.md   # AI 开发提示词与审查记录
└─ README.md
```

## 2. 环境要求

- Windows 10/11 或 Linux
- Python 3.10 或更高版本
- Node.js 18 或更高版本（建议使用 LTS）
- npm（随 Node.js 安装）

依赖只安装在项目目录的 Python `.venv` 和前端 `node_modules` 中，不需要全局安装 Python 包或 npm 包。SQLite 数据库文件也保存在 `backend/todo.db`。

## 3. Windows 部署

### 启动后端

打开 PowerShell，在项目根目录执行：

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

如果 PowerShell 阻止激活脚本，可以改用 CMD：

```bat
cd backend
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 启动前端

另开一个终端，在项目根目录执行：

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

打开终端显示的本地地址，通常是 http://localhost:5173 。前端开发服务器会把 `/api` 请求代理到 http://127.0.0.1:8000。

## 4. 接口文档

后端运行后访问：

- Swagger UI：http://127.0.0.1:8000/docs
- ReDoc：http://127.0.0.1:8000/redoc

### API 一览

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | `/api/todos` | 新增待办 |
| GET | `/api/todos?status=all` | 分页查看所有事项 |
| GET | `/api/todos?status=pending` | 分页查看待办 |
| GET | `/api/todos?status=completed` | 分页查看已完成 |
| GET | `/api/todos?q=关键词` | 按标题或描述关键字分页搜索 |
| GET | `/api/todos?tag=学习` | 按标签分页筛选 |
| GET | `/api/todos/{id}` | 按 ID 查询单条 |
| PATCH | `/api/todos/{id}` | 修改标题和描述 |
| PATCH | `/api/todos/{id}/status` | 修改单条状态 |
| PATCH | `/api/todos/bulk/status` | 批量修改状态 |
| PATCH | `/api/todos/{id}/tag` | 修改单条标签 |
| DELETE | `/api/todos/{id}` | 逻辑删除单条 |
| DELETE | `/api/todos?scope=pending` | 逻辑删除所有待办 |
| DELETE | `/api/todos?scope=completed` | 逻辑删除所有已完成 |
| DELETE | `/api/todos?scope=all` | 逻辑删除所有事项 |

分页参数：`page` 从 1 开始，`page_size` 默认为 10，最大为 100。列表返回 `items`、`total`、`page`、`page_size`、`total_pages`。

### 请求示例

新增：

```http
POST /api/todos
Content-Type: application/json

{"title":"复习数据结构","description":"复习图和树","tag":"学习"}
```

单条完成：

```http
PATCH /api/todos/1/status
Content-Type: application/json

{"status":"completed"}
```

批量将所有待办设为已完成：

```http
PATCH /api/todos/bulk/status
Content-Type: application/json

{"status":"completed","from_status":"pending"}
```

批量状态接口中 `status` 是目标状态，`from_status` 是需要被修改的原状态；省略 `from_status` 表示更新全部未删除事项。

修改标签：

```http
PATCH /api/todos/1/tag
Content-Type: application/json

{"tag":"紧急"}
```

## 5. 逻辑删除设计

数据表使用 `is_deleted` 布尔字段标记删除。删除操作只把该字段改为 `true`，不会执行 SQL `DELETE`。所有列表、关键词、标签、ID 查询，以及状态和标签修改接口，都会先限定 `is_deleted = false`。因此已删除事项既不会出现在查询结果中，也不能通过普通接口再次修改。

## 6. 测试

在后端终端（已激活 `.venv`）运行：

```powershell
pytest -q
```

要运行 requests 真实 HTTP 测试（脚本会自动启动隔离测试服务和临时数据库），另开终端进入 `backend` 并激活虚拟环境：

```powershell
python api_test.py
```

前端浏览器自动化测试（先在 `frontend` 目录执行 `npm.cmd install`，再执行 `npx.cmd playwright install chromium`）：

```powershell
npm.cmd run test:e2e
```

该测试会自动打开 Chromium，执行新增、按 ID 查询、完成状态修改、标签修改和删除流程。运行前请保持后端服务（8000）和前端 Vite 服务（5173）都已启动。

## 7. 注意事项

- 首次启动后端会自动创建 `backend/todo.db` 和数据表。
- `todo.db` 是运行时生成的数据文件，不需要提交也可以重新创建。
- 课程验收时建议先启动后端，再启动前端。
- 本项目用于本地课程作业演示，尚未加入用户登录、权限控制和生产环境部署配置。

## 8. 本次开发环境验证记录

在生成项目的运行环境中，已执行：

- `python -m compileall`：后端 Python 文件语法检查通过。
- `python -m pytest -q`：2 项 pytest 自动化测试通过。
- `python api_test.py`：29 项真实 HTTP API 自动化检查通过，使用独立临时数据库。
- Playwright 前端浏览器自动化脚本已加入项目；需在目标电脑安装 Chromium 后执行，当前尚未在本次生成环境中运行。

说明：目标 Windows 电脑仍需按前面的部署步骤安装依赖并复测。Vue 前端依赖需要在目标电脑执行 `npm install`；本次没有将 `node_modules` 打包进项目。
 
## 与ai对话
https://chatgpt.com/share/6b2e60f3-0180-83ec-be5a-b9f33c9a4e33 
https://chatgpt.com/share/6b2e6118-0c00-83ec-b54b-999eacdb8525
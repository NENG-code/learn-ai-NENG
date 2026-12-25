# FastAPI 后端

## Windows 部署

在项目根目录打开 PowerShell：

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

浏览器打开：
- 接口文档（Swagger）：http://127.0.0.1:8000/docs
- 另一种文档（ReDoc）：http://127.0.0.1:8000/redoc

数据库文件 `todo.db` 会自动创建在 `backend` 目录，不需要手动建表。

## 测试

另开一个 PowerShell 窗口，进入 `backend` 并激活虚拟环境：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

也可以在服务运行期间执行真实 HTTP 测试：

```powershell
python api_test.py
```

## 逻辑删除说明

删除接口只把 `is_deleted` 设置为 `true`，不会执行 SQL DELETE。所有列表、关键字、标签、ID 查询以及状态和标签修改都会过滤 `is_deleted = false` 的记录。

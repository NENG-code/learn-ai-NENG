"""
完整 HTTP API 自动化测试。

运行方式：
1. 在 backend 目录、项目虚拟环境中安装 requirements.txt
2. 关闭其他占用 8001 端口的程序
3. 执行：python api_test.py

脚本会自动在 8001 端口启动一个独立 FastAPI 服务，并使用临时 SQLite 数据库。
不会修改你平时在 8000 端口运行的 todo.db，也不会删除你的真实待办事项。
"""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8001"
BACKEND_DIR = Path(__file__).resolve().parent
SERVER = None
TEMP_DIR = None
PASSED = 0


def check(condition, message):
    global PASSED
    if not condition:
        raise AssertionError(f"测试失败：{message}")
    PASSED += 1
    print(f"[通过] {message}")


def request(method, path, **kwargs):
    response = requests.request(method, BASE + path, timeout=5, **kwargs)
    return response


def wait_server():
    for _ in range(60):
        if SERVER.poll() is not None:
            raise RuntimeError("测试服务器提前退出，请检查端口 8001 或启动日志。")
        try:
            r = requests.get(BASE + "/", timeout=1)
            if r.status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)
    raise TimeoutError("等待测试服务器启动超时。")


def create(title, description, tag):
    r = request("POST", "/api/todos", json={
        "title": title, "description": description, "tag": tag
    })
    check(r.status_code == 201, f"新增事项：{title}")
    return r.json()


def main():
    global SERVER, TEMP_DIR
    # 避免覆盖或读取用户正常使用的数据库：测试服务使用独立临时数据库。
    TEMP_DIR = tempfile.TemporaryDirectory(prefix="ai_todo_api_test_")
    db_path = Path(TEMP_DIR.name) / "test_todo.db"
    env = os.environ.copy()
    env["TODO_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"

    # 先检查端口是否空闲。
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", 8001)) == 0:
            raise RuntimeError("端口 8001 已被占用。请关闭占用该端口的程序后重试。")

    SERVER = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", "8001"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )

    try:
        wait_server()
        print("测试服务器已启动：http://127.0.0.1:8001")
        print("使用独立临时数据库，不会改动正式 todo.db。\\n")

        # 1. 新增：创建不同标签的待办事项
        a = create("测试Alpha学习任务", "关键词Alpha用于搜索", "学习")
        b = create("测试Beta生活任务", "日常生活事项", "生活")
        c = create("测试Gamma紧急任务", "需要优先处理", "紧急")
        aid, bid, cid = a["id"], b["id"], c["id"]

        check(a["is_completed"] is False and a["is_deleted"] is False,
              "新事项默认未完成且未删除")

        # 2. 分页、状态、关键词、标签查询
        r = request("GET", "/api/todos", params={"status": "all", "page": 1, "page_size": 2})
        data = r.json()
        check(r.status_code == 200 and data["total"] == 3 and len(data["items"]) == 2,
              "全部事项分页查询")
        check(data["page"] == 1 and data["page_size"] == 2 and data["total_pages"] == 2,
              "分页字段正确")

        r = request("GET", "/api/todos", params={"status": "pending", "page": 1, "page_size": 10})
        check(r.status_code == 200 and r.json()["total"] == 3, "查询所有待办事项")

        r = request("GET", "/api/todos", params={"status": "completed", "page": 1, "page_size": 10})
        check(r.status_code == 200 and r.json()["total"] == 0, "查询所有已完成事项")

        r = request("GET", "/api/todos", params={"q": "关键词Alpha", "page": 1, "page_size": 10})
        check(r.status_code == 200 and r.json()["total"] == 1
              and r.json()["items"][0]["id"] == aid, "关键词分页查询")

        r = request("GET", "/api/todos", params={"tag": "学习", "page": 1, "page_size": 10})
        check(r.status_code == 200 and r.json()["total"] == 1, "标签筛选分页查询")

        # 3. 按 ID 查询
        r = request("GET", f"/api/todos/{aid}")
        check(r.status_code == 200 and r.json()["id"] == aid, "根据 ID 查询事项")

        # 4. 单条状态修改：待办 -> 已完成 -> 待办
        r = request("PATCH", f"/api/todos/{aid}/status", json={"status": "completed"})
        check(r.status_code == 200 and r.json()["is_completed"] is True,
              "单条设置为已完成")
        r = request("PATCH", f"/api/todos/{aid}/status", json={"status": "pending"})
        check(r.status_code == 200 and r.json()["is_completed"] is False,
              "单条已完成事项恢复为待办")

        # 5. 批量状态修改：两种方向
        r = request("PATCH", "/api/todos/bulk/status",
                    json={"from_status": "pending", "status": "completed"})
        check(r.status_code == 200 and r.json()["affected"] == 3,
              "批量将待办事项设置为已完成")
        r = request("PATCH", "/api/todos/bulk/status",
                    json={"from_status": "completed", "status": "pending"})
        check(r.status_code == 200 and r.json()["affected"] == 3,
              "批量将已完成事项恢复为待办")

        # 6. 修改标签
        r = request("PATCH", f"/api/todos/{aid}/tag", json={"tag": "紧急"})
        check(r.status_code == 200 and r.json()["tag"] == "紧急", "通过 ID 修改标签")

        # 7. 单条逻辑删除，并验证删除后查询/修改均不可访问
        d = create("测试单条删除", "验证单条逻辑删除", "测试")
        did = d["id"]
        r = request("DELETE", f"/api/todos/{did}")
        check(r.status_code == 200 and r.json()["affected"] == 1, "单条逻辑删除")
        check(request("GET", f"/api/todos/{did}").status_code == 404,
              "逻辑删除后按 ID 查询返回 404")
        check(request("PATCH", f"/api/todos/{did}/tag", json={"tag": "学习"}).status_code == 404,
              "逻辑删除后不能修改标签")
        r = request("GET", "/api/todos", params={"status": "all", "page": 1, "page_size": 100})
        ids = [item["id"] for item in r.json()["items"]]
        check(did not in ids, "普通列表查询不返回已逻辑删除数据")

        # 8. 批量删除已完成事项
        r = request("PATCH", f"/api/todos/{cid}/status", json={"status": "completed"})
        check(r.status_code == 200, "准备批量删除：将测试事项设为已完成")
        r = request("DELETE", "/api/todos", params={"scope": "completed"})
        check(r.status_code == 200 and r.json()["affected"] == 1, "批量逻辑删除所有已完成事项")
        check(request("GET", f"/api/todos/{cid}").status_code == 404,
              "批量删除后已完成事项不可查询")

        # 9. 批量删除所有待办事项
        r = request("DELETE", "/api/todos", params={"scope": "pending"})
        check(r.status_code == 200 and r.json()["affected"] == 2, "批量逻辑删除所有待办事项")

        # 10. 批量删除全部事项
        create("测试全部删除", "验证 scope=all", "测试")
        r = request("DELETE", "/api/todos", params={"scope": "all"})
        check(r.status_code == 200 and r.json()["affected"] == 1, "批量逻辑删除全部事项")
        r = request("GET", "/api/todos", params={"status": "all", "page": 1, "page_size": 100})
        check(r.status_code == 200 and r.json()["total"] == 0,
              "所有普通查询均不返回已逻辑删除数据")

        print("\\n" + "=" * 48)
        print(f"测试完成：{PASSED} 项检查全部通过。")
        print("测试数据库为临时数据库，正式 todo.db 未被修改。")
        print("=" * 48)

    finally:
        if SERVER is not None:
            # 先结束测试服务器进程，确保 SQLite 数据库文件不再被占用。
            if SERVER.poll() is None:
                SERVER.terminate()
                try:
                    SERVER.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    SERVER.kill()
                    SERVER.wait(timeout=5)

        if TEMP_DIR is not None:
            # Windows 偶尔会在进程退出后短暂保留文件锁，稍等后重试清理。
            last_error = None
            for _ in range(10):
                try:
                    TEMP_DIR.cleanup()
                    last_error = None
                    break
                except PermissionError as exc:
                    last_error = exc
                    time.sleep(0.5)
            if last_error is not None:
                print(f"提示：临时测试文件暂时无法自动删除，可稍后手动删除：{TEMP_DIR.name}")


if __name__ == "__main__":
    main()

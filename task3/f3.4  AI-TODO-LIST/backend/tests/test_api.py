from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_todo_full_flow():
    created = client.post("/api/todos", json={"title": "测试待办", "description": "学习 FastAPI", "tag": "学习"})
    assert created.status_code == 201
    todo_id = created.json()["id"]

    assert client.get(f"/api/todos/{todo_id}").status_code == 200
    page = client.get("/api/todos", params={"status": "pending", "q": "FastAPI", "tag": "学习"}).json()
    assert any(item["id"] == todo_id for item in page["items"])

    changed = client.patch(f"/api/todos/{todo_id}/status", json={"status": "completed"})
    assert changed.status_code == 200 and changed.json()["is_completed"] is True
    tagged = client.patch(f"/api/todos/{todo_id}/tag", json={"tag": "紧急"})
    assert tagged.status_code == 200 and tagged.json()["tag"] == "紧急"

    deleted = client.delete(f"/api/todos/{todo_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/todos/{todo_id}").status_code == 404
    assert all(item["id"] != todo_id for item in client.get("/api/todos").json()["items"])


def test_bulk_status_and_bulk_delete():
    a = client.post("/api/todos", json={"title": "批量测试A", "tag": "生活"}).json()
    b = client.post("/api/todos", json={"title": "批量测试B", "tag": "生活"}).json()
    result = client.patch("/api/todos/bulk/status", json={"status": "completed", "from_status": "pending"})
    assert result.status_code == 200
    assert client.get(f"/api/todos/{a['id']}").json()["is_completed"] is True
    assert client.get(f"/api/todos/{b['id']}").json()["is_completed"] is True
    removed = client.delete("/api/todos", params={"scope": "completed"})
    assert removed.status_code == 200
    assert client.get(f"/api/todos/{a['id']}").status_code == 404

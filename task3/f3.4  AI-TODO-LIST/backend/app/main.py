from fastapi import FastAPI, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from .database import Base, engine, get_db
from .models import Todo
from .schemas import (TodoCreate, TodoOut, TodoStatusUpdate, TodoTagUpdate,
                      BulkStatusUpdate, PageOut, MessageOut)

Base.metadata.create_all(bind=engine)
app = FastAPI(
    title="AI TODO LIST API",
    description="待办事项管理 API。删除采用逻辑删除；所有普通查询和修改均忽略已删除数据。",
    version="1.0.0",
)


def active_todo_or_404(db: Session, todo_id: int) -> Todo:
    todo = db.scalar(select(Todo).where(Todo.id == todo_id, Todo.is_deleted.is_(False)))
    if todo is None:
        raise HTTPException(status_code=404, detail="待办事项不存在或已被删除")
    return todo


@app.get("/", tags=["系统"])
def root():
    return {"message": "AI TODO LIST API is running", "docs": "/docs"}


@app.post("/api/todos", response_model=TodoOut, status_code=status.HTTP_201_CREATED, tags=["待办事项"])
def create_todo(payload: TodoCreate, db: Session = Depends(get_db)):
    todo = Todo(title=payload.title.strip(), description=payload.description, tag=payload.tag.strip())
    if not todo.title or not todo.tag:
        raise HTTPException(status_code=422, detail="标题和标签不能为空")
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


@app.get("/api/todos", response_model=PageOut, tags=["待办事项"])
def list_todos(
    status_filter: str = Query("all", alias="status", pattern="^(all|pending|completed)$"),
    q: str | None = Query(None, description="按标题或描述关键字搜索"),
    tag: str | None = Query(None, description="按标签精确筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    conditions = [Todo.is_deleted.is_(False)]
    if status_filter == "pending":
        conditions.append(Todo.is_completed.is_(False))
    elif status_filter == "completed":
        conditions.append(Todo.is_completed.is_(True))
    if q and q.strip():
        keyword = f"%{q.strip()}%"
        conditions.append((Todo.title.ilike(keyword)) | (Todo.description.ilike(keyword)))
    if tag and tag.strip():
        conditions.append(Todo.tag == tag.strip())
    total = db.scalar(select(func.count()).select_from(Todo).where(*conditions)) or 0
    items = db.scalars(select(Todo).where(*conditions).order_by(Todo.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size}


@app.get("/api/todos/{todo_id}", response_model=TodoOut, tags=["待办事项"])
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    return active_todo_or_404(db, todo_id)


@app.patch("/api/todos/bulk/status", response_model=MessageOut, tags=["状态管理"])
def bulk_update_status(payload: BulkStatusUpdate, db: Session = Depends(get_db)):
    query = select(Todo).where(Todo.is_deleted.is_(False))
    if payload.from_status:
        query = query.where(Todo.is_completed.is_(payload.from_status == "completed"))
    todos = db.scalars(query).all()
    for todo in todos:
        todo.is_completed = payload.status == "completed"
    db.commit()
    return {"message": "批量更新成功", "affected": len(todos)}


@app.patch("/api/todos/{todo_id}/status", response_model=TodoOut, tags=["状态管理"])
def update_todo_status(todo_id: int, payload: TodoStatusUpdate, db: Session = Depends(get_db)):
    todo = active_todo_or_404(db, todo_id)
    todo.is_completed = payload.status == "completed"
    db.commit()
    db.refresh(todo)
    return todo


@app.patch("/api/todos/{todo_id}/tag", response_model=TodoOut, tags=["标签管理"])
def update_todo_tag(todo_id: int, payload: TodoTagUpdate, db: Session = Depends(get_db)):
    todo = active_todo_or_404(db, todo_id)
    todo.tag = payload.tag.strip()
    if not todo.tag:
        raise HTTPException(status_code=422, detail="标签不能为空")
    db.commit()
    db.refresh(todo)
    return todo


@app.delete("/api/todos/{todo_id}", response_model=MessageOut, tags=["删除管理"])
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = active_todo_or_404(db, todo_id)
    todo.is_deleted = True
    db.commit()
    return {"message": "待办事项已逻辑删除", "affected": 1}


@app.delete("/api/todos", response_model=MessageOut, tags=["删除管理"])
def bulk_delete_todos(
    scope: str = Query("all", pattern="^(all|pending|completed)$", description="删除范围：all、pending、completed"),
    db: Session = Depends(get_db),
):
    query = select(Todo).where(Todo.is_deleted.is_(False))
    if scope == "pending":
        query = query.where(Todo.is_completed.is_(False))
    elif scope == "completed":
        query = query.where(Todo.is_completed.is_(True))
    todos = db.scalars(query).all()
    for todo in todos:
        todo.is_deleted = True
    db.commit()
    return {"message": "批量逻辑删除成功", "affected": len(todos)}

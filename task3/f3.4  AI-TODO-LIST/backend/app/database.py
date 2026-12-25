import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

BASE_DIR = Path(__file__).resolve().parent.parent
# 正常运行时使用项目目录中的 todo.db；
# 自动化测试时可通过 TODO_DATABASE_URL 指定独立的临时数据库。
DATABASE_URL = os.getenv(
    "TODO_DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'todo.db').as_posix()}",
)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

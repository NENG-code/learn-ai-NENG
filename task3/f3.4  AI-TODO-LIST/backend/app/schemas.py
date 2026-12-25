from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Status = Literal["pending", "completed"]

class TodoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    tag: str = Field(default="其他", min_length=1, max_length=50)

class TodoStatusUpdate(BaseModel):
    status: Status

class TodoTagUpdate(BaseModel):
    tag: str = Field(min_length=1, max_length=50)

class BulkStatusUpdate(BaseModel):
    status: Status
    from_status: Status | None = None

class TodoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    tag: str
    is_completed: bool
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

class PageOut(BaseModel):
    items: list[TodoOut]
    total: int
    page: int
    page_size: int
    total_pages: int

class MessageOut(BaseModel):
    message: str
    affected: int | None = None

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime, timezone

app = FastAPI()

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]


class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)


class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(..., min_length=1)


def build_envelope(status_code: int, message: str, data: Any, error: Optional[str], path: str):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "path": path
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    body = build_envelope(500, "Lỗi hệ thống, vui lòng thử lại sau!", None, f"ERR-SYS-500: {type(exc).__name__}", str(request.url.path))
    return JSONResponse(status_code=500, content=body)


@app.get("/tasks")
def get_all_tasks(status: Optional[str] = None):
    result = tasks_db
    if status:
        result = [t for t in tasks_db if t["status"] == status]
    body = build_envelope(200, "Lấy danh sách công việc thành công!", result, None, "/tasks")
    return JSONResponse(status_code=200, content=body)


@app.post("/tasks")
def create_task(task_in: TaskCreateSchema):
    for t in tasks_db:
        if t["title"] == task_in.title:
            body = build_envelope(400, "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!", None, "ERR-TASK-01: Task conflict: Title field duplicates an existing record.", "/tasks")
            raise HTTPException(status_code=400, detail=body)

    new_id = max([t["id"] for t in tasks_db], default=0) + 1
    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }
    tasks_db.append(new_task)
    body = build_envelope(201, "Khởi tạo công việc mới thành công!", new_task, None, "/tasks")
    return JSONResponse(status_code=201, content=body)


@app.put("/tasks/{task_id}")
def update_task_status(task_id: int, status_in: TaskStatusUpdateSchema):
    task = None
    for t in tasks_db:
        if t["id"] == task_id:
            task = t
            break

    if task is None:
        body = build_envelope(404, "Lỗi: Không tìm thấy công việc này trong hệ thống!", None, "ERR-TASK-03: Task not found.", f"/tasks/{task_id}")
        raise HTTPException(status_code=404, detail=body)

    if task["status"] == "done":
        body = build_envelope(400, "Lỗi: Công việc đã hoàn thành, không thể cập nhật lùi trạng thái!", None, "ERR-TASK-04: Cannot revert status of a completed task.", f"/tasks/{task_id}")
        raise HTTPException(status_code=400, detail=body)

    task["status"] = status_in.status
    body = build_envelope(200, "Cập nhật tiến độ công việc thành công!", task, None, f"/tasks/{task_id}")
    return JSONResponse(status_code=200, content=body)


def calculate_team_metrics():
    total_tasks = len(tasks_db)
    completed_tasks = len([t for t in tasks_db if t["status"] == "done"])
    completion_rate_percentage = round((completed_tasks / total_tasks * 100), 2) if total_tasks > 0 else 0.0
    return total_tasks, completed_tasks, completion_rate_percentage


@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics():
    total_tasks, completed_tasks, completion_rate_percentage = calculate_team_metrics()
    data = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate_percentage": completion_rate_percentage
    }
    body = build_envelope(200, "Lấy số liệu thống kê hiệu suất nhóm thành công!", data, None, "/tasks/analytics/dashboard")
    return JSONResponse(status_code=200, content=body)
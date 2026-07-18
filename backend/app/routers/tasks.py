from fastapi import APIRouter, HTTPException, Request
from ..schemas import TaskCreate, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
def list_tasks(request: Request, client_id: int | None = None, deal_id: int | None = None,
               done: bool | None = None):
    return request.app.state.crm.list_tasks(client_id=client_id, deal_id=deal_id, done=done)


@router.post("")
def create_task(payload: TaskCreate, request: Request):
    return request.app.state.crm.create_task(**payload.model_dump())


@router.patch("/{task_id}")
def set_task_done(task_id: int, payload: TaskUpdate, request: Request):
    task = request.app.state.crm.set_task_done(task_id, payload.done)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@router.delete("/{task_id}")
def delete_task(task_id: int, request: Request):
    if not request.app.state.crm.delete_task(task_id):
        raise HTTPException(404, "Task not found")
    return {"deleted": True}

# ============================================================
#  routers/tasks.py  —  "The traffic controller"
#
#  Routes = the URL endpoints your API exposes.
#  Each route:
#    1. Receives an HTTP request
#    2. Validates the request data (Pydantic does this automatically)
#    3. Calls the appropriate crud function
#    4. Returns a response
#
#  We use APIRouter (not app directly) so this file stays modular.
#  main.py will register this router with a prefix like "/tasks".
# ============================================================

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

# ------------------------------------------------------------------
# APIRouter — a mini-app you attach to the main FastAPI app.
# prefix="/tasks"  → all routes here will start with /tasks
# tags=["Tasks"]   → groups these endpoints in the Swagger docs
# ------------------------------------------------------------------
router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
)


# ══════════════════════════════════════════════════════════════
#  CREATE  —  POST /tasks
# ══════════════════════════════════════════════════════════════
@router.post(
    "/",
    response_model=schemas.TaskResponse,        # FastAPI validates the return value against this
    status_code=status.HTTP_201_CREATED,        # Return 201 (Created) instead of default 200
    summary="Create a new task",
)
def create_task(
    task: schemas.TaskCreate,                   # FastAPI auto-parses + validates the JSON body
    db: Session = Depends(get_db),              # FastAPI calls get_db() and injects the session
):
    """
    Create a new task.

    - **title**: required, 1–200 characters
    - **description**: optional
    - **priority**: 1 (Low), 2 (Medium), 3 (High)
    """
    # Depends(get_db) ← this is FastAPI's Dependency Injection.
    # It calls get_db(), gets the yielded db session, and passes it here.
    # After this function returns, get_db()'s finally block closes the session.

    new_task = crud.create_task(db=db, task_data=task)
    return new_task


# ══════════════════════════════════════════════════════════════
#  READ ALL  —  GET /tasks
# ══════════════════════════════════════════════════════════════
@router.get(
    "/",
    response_model=schemas.TaskListResponse,
    summary="Get all tasks (with optional filters)",
)
def get_tasks(
    skip: int = Query(default=0, ge=0, description="Rows to skip (pagination offset)"),
    limit: int = Query(default=10, ge=1, le=100, description="Max rows to return"),
    is_completed: bool | None = Query(default=None, description="Filter by completion"),
    priority: int | None = Query(default=None, ge=1, le=3, description="Filter by priority"),
    search: str | None = Query(default=None, description="Search in title/description"),
    db: Session = Depends(get_db),
):
    """
    Get a list of tasks with optional filters and pagination.

    Try: GET /tasks?priority=2&is_completed=false&limit=5
    """
    # Query parameters (skip, limit, etc.) come from the URL:
    # GET /tasks?skip=0&limit=10&search=milk

    tasks, total = crud.get_tasks(
        db=db,
        skip=skip,
        limit=limit,
        is_completed=is_completed,
        priority=priority,
        search=search,
    )
    return {"total": total, "tasks": tasks}


# ══════════════════════════════════════════════════════════════
#  READ ONE  —  GET /tasks/{task_id}
# ══════════════════════════════════════════════════════════════
@router.get(
    "/{task_id}",
    response_model=schemas.TaskResponse,
    summary="Get a single task by ID",
)
def get_task(
    task_id: int,           # Path parameter — FastAPI extracts it from the URL
    db: Session = Depends(get_db),
):
    """
    Get a single task by its ID.

    - Returns 404 if the task does not exist.
    """
    # task_id comes from the URL path:
    # GET /tasks/42  →  task_id = 42

    task = crud.get_task(db=db, task_id=task_id)

    if task is None:
        # HTTPException tells FastAPI to return an error response.
        # It stops the function here — nothing below this runs.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id={task_id} not found",
        )

    return task


# ══════════════════════════════════════════════════════════════
#  UPDATE  —  PUT /tasks/{task_id}
# ══════════════════════════════════════════════════════════════
@router.put(
    "/{task_id}",
    response_model=schemas.TaskResponse,
    summary="Update a task (partial update supported)",
)
def update_task(
    task_id: int,
    task: schemas.TaskUpdate,               # Body: only send fields you want to change
    db: Session = Depends(get_db),
):
    """
    Update an existing task.

    You can send only the fields you want to update — others stay unchanged.

    Example body to mark complete:  `{"is_completed": true}`
    """
    updated_task = crud.update_task(db=db, task_id=task_id, task_data=task)

    if updated_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id={task_id} not found",
        )

    return updated_task


# ══════════════════════════════════════════════════════════════
#  DELETE  —  DELETE /tasks/{task_id}
# ══════════════════════════════════════════════════════════════
@router.delete(
    "/{task_id}",
    response_model=schemas.TaskResponse,    # Return the deleted task as confirmation
    summary="Delete a task",
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete a task by ID.

    Returns the deleted task data as confirmation.
    Returns 404 if the task does not exist.
    """
    deleted_task = crud.delete_task(db=db, task_id=task_id)

    if deleted_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id={task_id} not found",
        )

    return deleted_task


# ══════════════════════════════════════════════════════════════
#  BONUS: PATCH /tasks/complete-all  — bulk update
# ══════════════════════════════════════════════════════════════
@router.patch(
    "/complete-all",
    summary="Mark all incomplete tasks as complete",
)
def complete_all_tasks(db: Session = Depends(get_db)):
    count = crud.mark_all_complete(db=db)
    return {"message": f"Marked {count} task(s) as complete"}
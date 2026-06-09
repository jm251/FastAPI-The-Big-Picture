# ============================================================
#  crud.py  —  "The data layer" — pure database logic
#
#  CRUD = Create  Read  Update  Delete
#
#  ┌─────────────────────────────────────────────────────────┐
#  │  Rule: crud.py knows about the DATABASE but NOT FastAPI │
#  │  Rule: routes know about FastAPI but call crud.py       │
#  └─────────────────────────────────────────────────────────┘
#
#  Why separate routes from DB logic?
#    → Testability: you can test crud.py without running the server
#    → Reusability: multiple routes can share the same crud function
#    → Clarity: each file has ONE responsibility
# ============================================================

from sqlalchemy.orm import Session
from sqlalchemy import or_

import models
import schemas


# ══════════════════════════════════════════════════════════════
#  CREATE
# ══════════════════════════════════════════════════════════════

def create_task(db: Session, task_data: schemas.TaskCreate) -> models.Task:
    """
    INSERT a new task into the database.

    Steps:
      1. Create an ORM object from the Pydantic data
      2. Add it to the session (marks it for insertion)
      3. Commit → actually writes to the DB
      4. Refresh → re-reads the row from DB (gets auto-set fields like id, created_at)
      5. Return the ORM object
    """

    # task_data.model_dump() converts Pydantic → dict:
    # {"title": "Buy milk", "description": None, "priority": 1}
    #
    # **dict  "unpacks" it into keyword arguments:
    # models.Task(title="Buy milk", description=None, priority=1)
    db_task = models.Task(**task_data.model_dump())

    db.add(db_task)       # Stage the INSERT (not sent to DB yet)
    db.commit()           # Send the INSERT to the database
    db.refresh(db_task)   # Reload the row — now db_task.id and .created_at are set

    return db_task


# ══════════════════════════════════════════════════════════════
#  READ — multiple functions for different read scenarios
# ══════════════════════════════════════════════════════════════

def get_task(db: Session, task_id: int) -> models.Task | None:
    """
    SELECT a single task by its primary key (id).

    .first()   → returns the first match or None (never raises an error)
    .one()     → returns exactly one, raises if 0 or 2+ found
    .get(id)   → shortcut for primary key lookup (fastest)
    """
    return db.query(models.Task).filter(models.Task.id == task_id).first()
    # ↑ Equivalent SQL:  SELECT * FROM tasks WHERE id = task_id LIMIT 1


def get_tasks(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    is_completed: bool | None = None,
    priority: int | None = None,
    search: str | None = None,
) -> list[models.Task]:
    """
    SELECT multiple tasks with optional filters + pagination.

    Parameters:
      skip         → how many rows to skip (OFFSET in SQL)
      limit        → max rows to return (LIMIT in SQL)
      is_completed → filter by completion status (optional)
      priority     → filter by priority level (optional)
      search       → search in title OR description (optional)
    """

    # Start building the query — we'll chain .filter() calls onto it
    query = db.query(models.Task)

    # Conditionally add filters — only if the caller provided them
    if is_completed is not None:
        query = query.filter(models.Task.is_completed == is_completed)
        # SQL: WHERE is_completed = true/false

    if priority is not None:
        query = query.filter(models.Task.priority == priority)
        # SQL: WHERE priority = 1

    if search is not None:
        # or_() creates a SQL OR condition
        # ilike() is case-insensitive LIKE
        # %search% means "contains search anywhere"
        query = query.filter(
            or_(
                models.Task.title.ilike(f"%{search}%"),
                models.Task.description.ilike(f"%{search}%"),
            )
        )
        # SQL: WHERE title ILIKE '%milk%' OR description ILIKE '%milk%'

    # Count total BEFORE pagination (useful for the list response wrapper)
    total = query.count()

    # Apply pagination and return results
    tasks = (
        query
        .order_by(models.Task.created_at.desc())  # Newest first
        .offset(skip)                              # Skip the first N rows
        .limit(limit)                              # Take at most N rows
        .all()                                     # Execute and return a list
    )

    return tasks, total


# ══════════════════════════════════════════════════════════════
#  UPDATE
# ══════════════════════════════════════════════════════════════

def update_task(
    db: Session,
    task_id: int,
    task_data: schemas.TaskUpdate,
) -> models.Task | None:
    """
    UPDATE specific fields of a task.

    Strategy: fetch the task, update only the fields that were provided,
    then commit. This supports both PUT (full update) and PATCH (partial).
    """

    # First, find the existing task
    db_task = get_task(db, task_id)

    if db_task is None:
        return None   # Caller will handle the 404

    # model_dump(exclude_unset=True) is the KEY to partial updates.
    #
    # If the client sends: {"is_completed": true}
    #   exclude_unset=True  → {"is_completed": True}       ← CORRECT
    #   exclude_unset=False → {"title": None, "description": None, "is_completed": True, "priority": None}
    #
    # Without exclude_unset=True, you'd accidentally overwrite fields with None!
    update_data = task_data.model_dump(exclude_unset=True)

    # Apply each provided field to the ORM object
    for field, value in update_data.items():
        setattr(db_task, field, value)
        # setattr(db_task, "is_completed", True)
        # ↑ same as: db_task.is_completed = True

    db.commit()           # Save changes
    db.refresh(db_task)   # Reload — updated_at will now be set
    return db_task


# ══════════════════════════════════════════════════════════════
#  DELETE
# ══════════════════════════════════════════════════════════════

def delete_task(db: Session, task_id: int) -> models.Task | None:
    """
    DELETE a task by ID.
    Returns the deleted task (so the caller can confirm what was deleted),
    or None if the task didn't exist.
    """

    db_task = get_task(db, task_id)

    if db_task is None:
        return None

    db.delete(db_task)  # Stage the DELETE
    db.commit()         # Execute the DELETE

    return db_task      # Return the object (it's now detached from DB but still readable)


# ══════════════════════════════════════════════════════════════
#  BONUS: BULK UPDATE (toggle all tasks complete)
# ══════════════════════════════════════════════════════════════

def mark_all_complete(db: Session) -> int:
    """
    UPDATE tasks SET is_completed = true WHERE is_completed = false
    Returns the number of tasks updated.
    """
    updated_count = (
        db.query(models.Task)
        .filter(models.Task.is_completed == False)
        .update({"is_completed": True})    # Bulk update — no Python loop needed
    )
    db.commit()
    return updated_count
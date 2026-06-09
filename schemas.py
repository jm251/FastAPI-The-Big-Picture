# ============================================================
#  schemas.py  —  "The bodyguard" at your API door
#
#  Pydantic validates data coming IN (requests) and going OUT (responses).
#
#  ┌─────────────────────────────────────────────────────────┐
#  │  SQLAlchemy model  = shape of data IN THE DATABASE      │
#  │  Pydantic schema   = shape of data IN THE API           │
#  └─────────────────────────────────────────────────────────┘
#
#  Why separate? Because what the DB stores ≠ what the user sends.
#  Example: the DB auto-sets `created_at`, but users don't send it.
#           The DB stores passwords hashed, but we never return them.
# ============================================================

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


# ══════════════════════════════════════════════════════════════
#  SCHEMA INHERITANCE PATTERN  (the clean way to do Pydantic)
#
#  TaskBase        → shared fields (title, description, etc.)
#      ↓
#  TaskCreate      → fields needed when CREATING  (POST)
#  TaskUpdate      → fields allowed when UPDATING (PUT/PATCH)
#      ↓
#  TaskResponse    → fields returned in the RESPONSE (GET/POST/PUT)
#
#  This avoids copy-pasting fields across multiple schemas.
# ══════════════════════════════════════════════════════════════


# ------------------------------------------------------------------
# BASE SCHEMA — shared fields
# These are the fields both Create and Update will share.
# ------------------------------------------------------------------
class TaskBase(BaseModel):

    title: str = Field(
        ...,                        # "..." means REQUIRED (no default)
        min_length=1,
        max_length=200,
        description="Task title",
        examples=["Buy groceries"],
    )

    description: Optional[str] = Field(
        default=None,               # Optional — if not provided, use None
        max_length=1000,
        description="Detailed description of the task",
    )

    priority: int = Field(
        default=1,
        ge=1,                       # ge = greater than or equal to 1
        le=3,                       # le = less than or equal to 3
        description="1=Low  2=Medium  3=High",
    )


# ------------------------------------------------------------------
# CREATE SCHEMA — used in POST /tasks
#
# Inherits all fields from TaskBase.
# User sends: title, description, priority
# User does NOT send: id, is_completed, created_at (DB handles those)
# ------------------------------------------------------------------
class TaskCreate(TaskBase):
    pass    # Nothing extra needed — TaskBase has everything for creation


# ------------------------------------------------------------------
# UPDATE SCHEMA — used in PUT /tasks/{id}
#
# ALL fields are Optional here because PATCH/PUT might only
# update one field at a time. If a field is None, we skip it.
#
# NOTE: We don't inherit TaskBase here because Base has required fields.
#       Instead we redefine everything as Optional.
# ------------------------------------------------------------------
class TaskUpdate(BaseModel):

    title: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    description: Optional[str] = Field(default=None, max_length=1000)

    is_completed: Optional[bool] = Field(default=None)

    priority: Optional[int] = Field(default=None, ge=1, le=3)


# ------------------------------------------------------------------
# RESPONSE SCHEMA — what the API sends BACK to the client
#
# This includes fields like id, is_completed, created_at
# that are set by the database — not by the user.
# ------------------------------------------------------------------
class TaskResponse(TaskBase):

    id: int
    is_completed: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # ── model_config ──────────────────────────────────────────────
    # By default Pydantic only works with plain dicts.
    # from_attributes=True tells Pydantic:
    #   "It's okay to read data from SQLAlchemy ORM objects too."
    #
    # Without this, TaskResponse(task_orm_object) would FAIL.
    # With this, Pydantic reads task.id, task.title, etc. directly.
    # (In Pydantic v1 this was called  orm_mode = True)
    # ──────────────────────────────────────────────────────────────
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------
# EXTRA: A response wrapper for list endpoints
#
# Instead of returning a raw list, wrap it with metadata.
# This makes it easier to add pagination later.
#
#   {
#     "total": 5,
#     "tasks": [ {...}, {...}, ... ]
#   }
# ------------------------------------------------------------------
class TaskListResponse(BaseModel):
    total: int
    tasks: list[TaskResponse]
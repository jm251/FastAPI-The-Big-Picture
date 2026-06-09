# FastAPI CRUD — From Zero to Running API

## The Big Picture

```
HTTP Request
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  main.py                                                │
│  FastAPI app — receives the request, routes it          │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  routers/tasks.py                                       │
│  Route handler — validates input with Pydantic,         │
│  calls the right crud function                          │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  schemas.py (Pydantic)                                  │
│  Validates & shapes request/response data               │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  crud.py                                                │
│  Pure database logic — no FastAPI here                  │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  models.py (SQLAlchemy)                                 │
│  Python classes that map to DB tables                   │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  database.py                                            │
│  DB connection, engine, session factory                 │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
                    🗄️  tasks.db (SQLite)
```

---

## Quick Start

```bash
# Install dependencies
python -m pip install fastapi uvicorn sqlalchemy pydantic alembic

# Run the server
python -m uvicorn main:app --reload

# Open in browser
# http://127.0.0.1:8000/docs   ← interactive Swagger UI
```

---

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | /tasks/ | Create a new task |
| GET | /tasks/ | Get all tasks (with filters) |
| GET | /tasks/{id} | Get one task by ID |
| PUT | /tasks/{id} | Update a task |
| DELETE | /tasks/{id} | Delete a task |
| PATCH | /tasks/complete-all | Mark all tasks complete |

---

## File Roles

| File | Role | Knows about |
|------|------|-------------|
| `database.py` | DB connection | SQLAlchemy engine, session |
| `models.py` | DB table blueprints | SQLAlchemy, database.py |
| `schemas.py` | API data shapes | Pydantic only |
| `crud.py` | DB operations | models, schemas, SQLAlchemy |
| `routers/tasks.py` | HTTP endpoints | FastAPI, crud, schemas |
| `main.py` | App entry point | FastAPI, routers, database |

---

## Key Concepts

**Dependency Injection** (`Depends`)
FastAPI automatically calls `get_db()` and passes the session to your route.
When the route finishes, the session is automatically closed.

**Pydantic vs SQLAlchemy**
- SQLAlchemy model = what the database stores
- Pydantic schema = what the API sends/receives
They are separate on purpose.

**`exclude_unset=True`**
The secret to partial updates. Only fields explicitly sent by the client
are included. Fields not sent are completely ignored (not set to None).

**`model_config = {"from_attributes": True}`**
Lets Pydantic read data from SQLAlchemy ORM objects directly.
Without this, you'd have to manually convert ORM objects to dicts.


# ============================================================
#  alembic_guide.py  —  How to use Alembic migrations
#
#  Alembic is a database migration tool.
#  Migration = a versioned script that changes your DB schema.
#
#  WHY use Alembic instead of create_all()?
#  ─────────────────────────────────────────
#  create_all() only CREATES new tables — it never modifies existing ones.
#  If you add a column to your model, create_all() ignores it.
#
#  Alembic TRACKS every schema change and can:
#    → Apply changes to an existing DB (upgrade)
#    → Roll back changes (downgrade)
#    → Show you the history of all migrations
#
#  Think of it like Git, but for your database schema.
# ============================================================


# ══════════════════════════════════════════════════════════════
#  STEP 1: Install Alembic
# ══════════════════════════════════════════════════════════════
#
#   pip install alembic
#


# ══════════════════════════════════════════════════════════════
#  STEP 2: Initialize Alembic in your project
# ══════════════════════════════════════════════════════════════
#
#   alembic init alembic
#
#   This creates:
#     alembic/
#       env.py           ← configure your DB connection here
#       versions/        ← your migration scripts live here
#       script.py.mako   ← template for new migrations
#     alembic.ini        ← main config file


# ══════════════════════════════════════════════════════════════
#  STEP 3: Edit alembic/env.py
# ══════════════════════════════════════════════════════════════
#
#  Open alembic/env.py and make TWO changes:
#
#  Change 1: Point to your database URL
#    FIND:   config.set_main_option("sqlalchemy.url", ...)
#    OR in alembic.ini, find:  sqlalchemy.url = ...
#    SET IT TO: sqlite:///./tasks.db
#
#  Change 2: Point to your models' Base (so Alembic can auto-detect changes)
#    ADD THESE LINES near the top of env.py:
#
#      import sys
#      sys.path.insert(0, ".")      # makes sure Python finds your modules
#
#      from database import Base    # your Base from database.py
#      from models import Task      # import ALL your models
#
#      target_metadata = Base.metadata   # replace the existing None
#
#  BEFORE the change:
#    target_metadata = None
#
#  AFTER the change:
#    from database import Base
#    from models import Task
#    target_metadata = Base.metadata


# ══════════════════════════════════════════════════════════════
#  STEP 4: Create your first migration (auto-generate)
# ══════════════════════════════════════════════════════════════
#
#   alembic revision --autogenerate -m "create tasks table"
#
#   --autogenerate  → Alembic compares your models to the DB
#                     and writes the migration script FOR you
#   -m "..."        → a short description (like a git commit message)
#
#   This creates: alembic/versions/abc123_create_tasks_table.py


# ══════════════════════════════════════════════════════════════
#  STEP 5: Review the generated migration
# ══════════════════════════════════════════════════════════════
#
#  Open the generated file — it looks like this:
#
#   def upgrade() -> None:
#       op.create_table('tasks',
#           sa.Column('id', sa.Integer(), nullable=False),
#           sa.Column('title', sa.String(length=200), nullable=False),
#           sa.Column('description', sa.Text(), nullable=True),
#           sa.Column('is_completed', sa.Boolean(), nullable=False),
#           ...
#       )
#
#   def downgrade() -> None:
#       op.drop_table('tasks')
#
#  upgrade()   = what to do when you apply this migration
#  downgrade() = how to UNDO it
#
#  Always READ the generated migration before running it!


# ══════════════════════════════════════════════════════════════
#  STEP 6: Apply the migration
# ══════════════════════════════════════════════════════════════
#
#   alembic upgrade head
#
#   "head" means: apply ALL pending migrations up to the latest.
#   You can also use a specific revision ID:
#     alembic upgrade abc123


# ══════════════════════════════════════════════════════════════
#  COMMON ALEMBIC COMMANDS
# ══════════════════════════════════════════════════════════════
#
#  Create a new auto-generated migration:
#    alembic revision --autogenerate -m "add priority column"
#
#  Apply all pending migrations:
#    alembic upgrade head
#
#  Roll back the last migration:
#    alembic downgrade -1
#
#  Roll back to the very beginning:
#    alembic downgrade base
#
#  Show current version:
#    alembic current
#
#  Show migration history:
#    alembic history --verbose


# ══════════════════════════════════════════════════════════════
#  EXAMPLE: Adding a new column with Alembic
# ══════════════════════════════════════════════════════════════
#
#  Scenario: You want to add a "due_date" column to Task.
#
#  Step 1 — Add to models.py:
#    from sqlalchemy import Date
#    due_date = Column(Date, nullable=True)
#
#  Step 2 — Generate the migration:
#    alembic revision --autogenerate -m "add due_date to tasks"
#
#  Step 3 — Review the generated file:
#    def upgrade():
#        op.add_column('tasks',
#            sa.Column('due_date', sa.Date(), nullable=True)
#        )
#
#    def downgrade():
#        op.drop_column('tasks', 'due_date')
#
#  Step 4 — Apply it:
#    alembic upgrade head
#
#  Done! Your database now has the due_date column.
#  Your existing data is untouched.


# ══════════════════════════════════════════════════════════════
#  create_all() vs Alembic — when to use which
# ══════════════════════════════════════════════════════════════
#
#  create_all()
#    ✅ Perfect for: learning, quick prototypes, fresh databases
#    ❌ Bad for: production, existing databases with real data
#
#  Alembic
#    ✅ Perfect for: production, team projects, evolving schemas
#    ✅ Supports: adding columns, renaming tables, data migrations
#    ❌ Slight overhead: must initialize and manage migration files
#
#  Rule of thumb:
#    Learning/solo side project  →  start with create_all()
#    Real app / team / prod      →  use Alembic from day one
# FastAPI-The-Big-Picture

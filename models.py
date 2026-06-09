# ============================================================
#  models.py  —  "The blueprint" of your database tables
#
#  SQLAlchemy lets you define database tables as Python classes.
#  This pattern is called ORM (Object Relational Mapping).
#
#  ORM = instead of writing raw SQL like:
#          SELECT * FROM tasks WHERE id = 1
#        you write Python like:
#          db.query(Task).filter(Task.id == 1).first()
# ============================================================

from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.sql import func      # func.now() → current timestamp

from database import Base            # The Base class we created in database.py


# ------------------------------------------------------------------
# TASK MODEL
#
# Each class = one database table.
# Each Column = one column in that table.
#
# When you call Base.metadata.create_all(engine) in main.py,
# SQLAlchemy reads ALL classes that inherit from Base and
# creates their tables if they don't exist.
# ------------------------------------------------------------------
class Task(Base):

    # __tablename__ tells SQLAlchemy what to name the table in the DB
    __tablename__ = "tasks"

    # ── Columns ─────────────────────────────────────────────────
    #
    # Column(type, options...)
    #
    # primary_key=True  → this column uniquely identifies each row
    # index=True        → creates a DB index for faster lookups
    # nullable=False    → the column CANNOT be empty (SQL NOT NULL)
    # default=...       → Python-side default value
    # server_default=...→ DB-side default value
    # ──────────────────────────────────────────────────────────────

    id = Column(
        Integer,
        primary_key=True,   # Auto-incremented unique ID
        index=True,         # Indexed for fast lookups by ID
    )

    title = Column(
        String(200),        # VARCHAR(200) in the database
        nullable=False,     # Title is required — can't be null
        index=True,         # Index it so searching by title is fast
    )

    description = Column(
        Text,               # TEXT type — unlimited length string
        nullable=True,      # Description is optional
    )

    is_completed = Column(
        Boolean,
        default=False,      # New tasks are NOT completed by default
        nullable=False,
    )

    priority = Column(
        Integer,
        default=1,          # 1=Low, 2=Medium, 3=High
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),  # DB sets this automatically on insert
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now(),        # DB updates this automatically on update
    )

    # ── Python helper ─────────────────────────────────────────────
    # __repr__ is just for debugging — it prints a nice string
    # when you print() or inspect a Task object in the terminal.
    def __repr__(self):
        return f"<Task id={self.id} title='{self.title}' done={self.is_completed}>"


# ------------------------------------------------------------------
# WANT RELATIONSHIPS? Here's a preview.
#
# If you had a User model, you could add:
#
#   from sqlalchemy import ForeignKey
#   from sqlalchemy.orm import relationship
#
#   class User(Base):
#       __tablename__ = "users"
#       id    = Column(Integer, primary_key=True)
#       name  = Column(String)
#       tasks = relationship("Task", back_populates="owner")
#
#   class Task(Base):
#       ...
#       owner_id = Column(Integer, ForeignKey("users.id"))
#       owner    = relationship("User", back_populates="tasks")
#
# Then you could do:  task.owner.name  or  user.tasks[0].title
# ------------------------------------------------------------------
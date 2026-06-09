# ============================================================
#  database.py  —  "The plumber" of your app
#  This file does ONE job: connect Python to your database.
#  Everything else (models, crud, routes) just imports from here.
# ============================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ------------------------------------------------------------------
# 1. DATABASE URL
#    This is the "address" of your database.
#    Format varies by database:
#      SQLite   → "sqlite:///./myapp.db"         (file on disk, great for dev)
#      Postgres → "postgresql://user:pw@host/db"  (production ready)
#      MySQL    → "mysql+pymysql://user:pw@host/db"
#
#    We use SQLite here so you need ZERO setup — just run the app.
# ------------------------------------------------------------------
DATABASE_URL = "sqlite:///./tasks.db"


# ------------------------------------------------------------------
# 2. ENGINE
#    The engine is the actual connection to the database.
#    Think of it like the database "driver".
#
#    connect_args={"check_same_thread": False}
#    → This is a SQLite-only quirk. SQLite was built to be used
#      by one thread at a time, but FastAPI uses multiple threads.
#      This flag tells SQLite: "relax, it's fine."
#      You do NOT need this for Postgres/MySQL.
# ------------------------------------------------------------------
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite only
)


# ------------------------------------------------------------------
# 3. SESSION FACTORY (SessionLocal)
#    A "session" is a temporary workspace for talking to the DB.
#    You open a session → do your queries → close the session.
#
#    SessionLocal is a factory (a class) that creates new sessions.
#    We call SessionLocal() to get one session.
#
#    autocommit=False  → changes aren't saved until you call db.commit()
#    autoflush=False   → changes aren't sent to DB until you commit/flush
#    bind=engine       → use the engine we created above
# ------------------------------------------------------------------
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ------------------------------------------------------------------
# 4. BASE CLASS
#    All your SQLAlchemy models (database tables) will inherit
#    from this Base class. It gives them superpowers like
#    __tablename__, Column, and the ability to create tables.
# ------------------------------------------------------------------
Base = declarative_base()


# ------------------------------------------------------------------
# 5. get_db() — THE DEPENDENCY
#    FastAPI's "Dependency Injection" system will call this function
#    before every route that needs a DB session.
#
#    How it works:
#      - Opens a fresh DB session
#      - Yields it to the route handler (route does its work)
#      - After the route finishes (even if it crashes), closes the session
#
#    The "yield" + "finally" pattern is called a context manager.
#    It GUARANTEES the session is always closed — no connection leaks.
# ------------------------------------------------------------------
def get_db():
    db = SessionLocal()       # Open a new session
    try:
        yield db              # Hand it to whoever asked for it
    finally:
        db.close()            # Always close, even on errors
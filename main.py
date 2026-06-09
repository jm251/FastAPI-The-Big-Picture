# ============================================================
#  main.py  —  "The front door" of your application
#
#  This file:
#    1. Creates the FastAPI app
#    2. Creates all database tables on startup
#    3. Registers the router(s)
#    4. Adds app-wide settings (CORS, lifespan, etc.)
#
#  Run with:  python -m uvicorn main:app --reload
#             │       │   │
#             │       │   └─ the `app` variable in this file
#             │       └──── the filename (main.py)
#             └──────────── the ASGI server
# ============================================================

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models
from database import engine
from routers import tasks


# ------------------------------------------------------------------
# LIFESPAN — code that runs on startup and shutdown
#
# @asynccontextmanager makes this an async context manager.
# The code BEFORE yield runs on startup.
# The code AFTER yield runs on shutdown.
#
# Old way (still works): @app.on_event("startup")
# New way (recommended): lifespan=
# ------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── STARTUP ────────────────────────────────────────────────
    # create_all() reads all classes that inherit from Base
    # and creates their tables in the database if they don't exist yet.
    #
    # checkfirst=True (default) → skips tables that already exist
    #
    # NOTE: In production, use Alembic migrations instead.
    #       create_all is great for learning/prototyping.
    print("Starting up - creating database tables...")
    models.Base.metadata.create_all(bind=engine)
    print("Database tables ready.")

    yield  # ← the app runs here

    # ── SHUTDOWN ───────────────────────────────────────────────
    print("Shutting down.")


# ------------------------------------------------------------------
# CREATE THE APP
# ------------------------------------------------------------------
app = FastAPI(
    title="Task Manager API",
    description="A clean FastAPI CRUD example with SQLAlchemy + Pydantic",
    version="1.0.0",
    lifespan=lifespan,
)


# ------------------------------------------------------------------
# CORS MIDDLEWARE
#
# CORS = Cross-Origin Resource Sharing.
# Browsers block requests from domain A to domain B by default.
# This middleware tells the browser: "it's okay, I allow these origins."
#
# In development, allow_origins=["*"] is fine.
# In production, list your actual frontend domain(s).
# ------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Which origins can call the API
    allow_credentials=True,
    allow_methods=["*"],          # GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],          # Authorization, Content-Type, etc.
)


# ------------------------------------------------------------------
# REGISTER ROUTERS
#
# include_router() attaches all routes from tasks.router to the app.
# Since tasks.router already has prefix="/tasks", all its routes
# will be available at /tasks/...
# ------------------------------------------------------------------
app.include_router(tasks.router)


# ------------------------------------------------------------------
# ROOT ENDPOINT — a simple health-check
# ------------------------------------------------------------------
@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Task Manager API is running",
        "docs": "/docs",       # Swagger UI
        "redoc": "/redoc",     # ReDoc UI
    }


# ------------------------------------------------------------------
# HOW TO RUN
#
#   Install dependencies first:
#     pip install fastapi uvicorn sqlalchemy pydantic alembic
#
#   Start the server:
#     python -m uvicorn main:app --reload
#
#   Then open:
#     http://127.0.0.1:8000/docs   ← interactive API explorer
#     http://127.0.0.1:8000/redoc  ← clean documentation
#
# ------------------------------------------------------------------

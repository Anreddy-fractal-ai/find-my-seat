import os

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from database import Base, engine
import models


# --------------------------------------------------
# 1. Load environment variables
# --------------------------------------------------

load_dotenv()

SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if (
    not SESSION_SECRET_KEY
    or SESSION_SECRET_KEY == "replace_with_a_secure_random_secret"
):
    raise RuntimeError(
        "SESSION_SECRET_KEY must be configured in the .env file"
    )


# --------------------------------------------------
# 2. Create FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="Online Support Ticket Management System",
    description=(
        "A REST API developed using FastAPI, SQLite, "
        "SQLAlchemy and Pydantic. "
        "The system supports user registration, "
        "session-based authentication, role-based authorization, "
        "support ticket management, dashboards, logging, "
        "caching and automated testing."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# --------------------------------------------------
# 3. Configure session middleware
# --------------------------------------------------

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="support_ticket_session",
    max_age=3600,
    same_site="lax",
    https_only=False,
)


# --------------------------------------------------
# 4. Create database tables
# --------------------------------------------------

# Importing models registers both SQLAlchemy tables.
# create_all creates missing tables without deleting data.

Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# 5. Home endpoint
# --------------------------------------------------

@app.get(
    "/",
    tags=["Application"],
    summary="Application Home",
)
def home():

    return {
        "message": "Welcome to Online Support Ticket Management System",
        "status": "running",
        "version": "1.0.0",
    }


# --------------------------------------------------
# 6. Health check endpoint
# --------------------------------------------------

@app.get(
    "/health",
    tags=["Application"],
    summary="Application Health Check",
)
def health_check():

    return {
        "status": "healthy",
        "application": "Online Support Ticket Management System",
    }
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY or SESSION_SECRET_KEY == "replace_with_a_secure_random_secret":
    raise RuntimeError("SESSION_SECRET_KEY must be configured")

app = FastAPI(
    title="Online Support Ticket Management System",
    description=(
        "A FastAPI REST API for managing support tickets "
        "with session authentication, role-based authorization, "
        "logging, caching, and automated testing."
    ),
    version="1.0.0",
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    same_site="lax",
    https_only=False,
)


@app.get("/", tags=["Application"])
def home():
    return {
        "message": "Welcome to Online Support Ticket Management System",
        "status": "running",
        "version": "1.0.0",
    }
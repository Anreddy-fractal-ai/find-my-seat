import os

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from database import Base, engine
import models
from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from schemas import UserRegister, UserResponse

import crud
from fastapi import Request

from schemas import UserLogin
from auth import (
    verify_password,
    get_current_user,
    require_normal_user,
    require_admin,
)

from typing import List

from schemas import (
    TicketCreate,
    TicketUpdate,
    TicketPatch,
    TicketResponse,
)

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

# --------------------------------------------------
# User registration
# --------------------------------------------------

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"],
    summary="Register a new user"
)
def register_user(
    user: UserRegister,
    db: Session = Depends(get_db)
):

    # bcrypt supports a maximum of 72 password bytes.
    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password must not exceed 72 bytes"
        )

    try:
        existing_user = crud.get_user_by_email(
            db,
            user.email
        )

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        new_user = crud.create_user(
            db,
            user
        )

        return new_user

    except HTTPException:
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="A database error occurred"
        )


# --------------------------------------------------
# User login
# --------------------------------------------------

@app.post(
    "/login",
    tags=["Authentication"],
    summary="Login using email and password"
)
def login_user(
    credentials: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):

    user = crud.get_user_by_email(
        db,
        credentials.email
    )

    if not user or not verify_password(
        credentials.password,
        user.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    # Remove any existing session before login.
    request.session.clear()

    request.session["user_id"] = user.id
    request.session["role"] = user.role

    return {
        "message": "Login successful",
        "user_id": user.id,
        "role": user.role
    }
# --------------------------------------------------
# User logout
# --------------------------------------------------

@app.post(
    "/logout",
    tags=["Authentication"],
    summary="Logout and clear session"
)
def logout_user(
    request: Request
):

    request.session.clear()

    return {
        "message": "Logout successful"
    }


# --------------------------------------------------
# Protected authentication test endpoint
# --------------------------------------------------

@app.get(
    "/me",
    response_model=UserResponse,
    tags=["Authentication"],
    summary="Get currently logged-in user"
)
def get_my_profile(
    current_user: models.User = Depends(get_current_user)
):

    return current_user


# --------------------------------------------------
# Ticket ownership verification
# --------------------------------------------------

def get_accessible_ticket(
    db: Session,
    ticket_id: int,
    current_user: models.User
):

    ticket = crud.get_ticket_by_id(
        db,
        ticket_id
    )

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    if (
        current_user.role != "admin"
        and ticket.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    return ticket

@app.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Support Tickets"],
    summary="Create a support ticket"
)
def create_support_ticket(
    ticket: TicketCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_normal_user)
):

    return crud.create_ticket(
        db,
        ticket,
        current_user.id
    )

@app.get(
    "/tickets",
    response_model=List[TicketResponse],
    tags=["Support Tickets"],
    summary="Retrieve personal support tickets"
)
def list_support_tickets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    return crud.get_user_tickets(
        db,
        current_user.id
    )

@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"],
    summary="Retrieve an individual ticket"
)
def get_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    return get_accessible_ticket(
        db,
        ticket_id,
        current_user
    )
@app.put(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"],
    summary="Update an entire ticket"
)
def put_support_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    ticket = get_accessible_ticket(
        db,
        ticket_id,
        current_user
    )

    return crud.update_ticket(
        db,
        ticket,
        ticket_data.model_dump()
    )
@app.patch(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"],
    summary="Partially update a ticket"
)
def patch_support_ticket(
    ticket_id: int,
    ticket_data: TicketPatch,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    ticket = get_accessible_ticket(
        db,
        ticket_id,
        current_user
    )

    update_data = ticket_data.model_dump(
        exclude_unset=True
    )

    return crud.update_ticket(
        db,
        ticket,
        update_data
    )

@app.delete(
    "/tickets/{ticket_id}",
    status_code=status.HTTP_200_OK,
    tags=["Support Tickets"],
    summary="Delete a support ticket"
)
def delete_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    ticket = get_accessible_ticket(
        db,
        ticket_id,
        current_user
    )

    crud.delete_ticket(
        db,
        ticket
    )

    return {
        "message": "Ticket deleted successfully"
    }

@app.delete(
    "/tickets/{ticket_id}",
    status_code=status.HTTP_200_OK,
    tags=["Support Tickets"],
    summary="Delete a support ticket"
)
def delete_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    ticket = get_accessible_ticket(
        db,
        ticket_id,
        current_user
    )

    crud.delete_ticket(
        db,
        ticket
    )

    return {
        "message": "Ticket deleted successfully"
    }



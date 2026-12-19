import os
from typing import List

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    status,
)
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from database import Base, engine, get_db
from ticket_service import TicketService, get_ticket_service
from logging_config import logger

from cache import (
    get_cached_tickets,
    set_cached_tickets,
    invalidate_ticket_cache,
)

import models
import crud

from schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    TicketCreate,
    TicketUpdate,
    TicketPatch,
    TicketResponse,
    UserDashboardResponse,
    AdminDashboardResponse,
    AdminTicketResponse,
    AdminTicketPatch,
)

from auth import (
    verify_password,
    get_current_user,
    require_normal_user,
    require_admin,
)


# ==================================================
# 1. ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv()

SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if (
    not SESSION_SECRET_KEY
    or SESSION_SECRET_KEY == "replace_with_a_secure_random_secret"
):
    raise RuntimeError(
        "SESSION_SECRET_KEY must be configured in the .env file"
    )


# ==================================================
# 2. FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="Online Support Ticket Management System",
    description=(
        "FastAPI REST API for support ticket management "
        "with session authentication, authorization, "
        "logging, caching and automated testing."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ==================================================
# 3. SESSION MIDDLEWARE
# ==================================================

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="support_ticket_session",
    max_age=3600,
    same_site="lax",
    https_only=False,
)


# ==================================================
# 4. EXCEPTION HANDLERS
# ==================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    logger.warning(
        "Validation failure | method=%s | path=%s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=422,
        content={
            "detail": jsonable_encoder(
                exc.errors(),
                exclude={"input"}
            )
        }
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):
    if exc.status_code == 401:
        logger.warning(
            "Unauthorized access | method=%s | path=%s",
            request.method,
            request.url.path
        )

    elif exc.status_code == 403:
        logger.warning(
            "Forbidden access | method=%s | path=%s",
            request.method,
            request.url.path
        )

    elif exc.status_code == 404:
        logger.warning(
            "Resource not found | method=%s | path=%s",
            request.method,
            request.url.path
        )

    else:
        logger.warning(
            "HTTP error | status=%s | method=%s | path=%s",
            exc.status_code,
            request.method,
            request.url.path
        )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=getattr(exc, "headers", None)
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError
):
    logger.error(
        "Database operation failed | method=%s | path=%s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "A database error occurred"}
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception
):
    logger.error(
        "Unexpected application exception | method=%s | path=%s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred"}
    )


# ==================================================
# 5. DATABASE INITIALIZATION
# ==================================================

@app.on_event("startup")
def initialize_database():
    if os.getenv("APP_ENV") == "testing":
        logger.info(
            "Testing environment detected: "
            "application database initialization skipped"
        )
        return

    Base.metadata.create_all(bind=engine)

    logger.info(
        "Application database initialized successfully"
    )


# ==================================================
# 6. APPLICATION ENDPOINTS
# ==================================================

@app.get("/", tags=["Application"])
def home():
    return {
        "message": "Welcome to Online Support Ticket Management System",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health", tags=["Application"])
def health_check():
    return {
        "status": "healthy",
        "application": "Online Support Ticket Management System"
    }


# ==================================================
# 7. USER REGISTRATION
# ==================================================

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"]
)
def register_user(
    user: UserRegister,
    db: Session = Depends(get_db)
):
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
            logger.warning(
                "Registration failed | duplicate email"
            )
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        new_user = crud.create_user(db, user)

        logger.info(
            "Registration successful | user_id=%s",
            new_user.id
        )

        return new_user

    except HTTPException:
        raise

    except IntegrityError:
        db.rollback()

        logger.warning(
            "Registration conflict | duplicate email"
        )

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    except SQLAlchemyError:
        db.rollback()

        logger.exception(
            "Database failure during registration"
        )

        raise HTTPException(
            status_code=500,
            detail="A database error occurred"
        )


# ==================================================
# 8. USER LOGIN
# ==================================================

@app.post("/login", tags=["Authentication"])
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
        logger.warning(
            "Login failed | invalid credentials"
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        logger.warning(
            "Login failed | inactive account | user_id=%s",
            user.id
        )

        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["role"] = user.role

    logger.info(
        "Login successful | user_id=%s | role=%s",
        user.id,
        user.role
    )

    return {
        "message": "Login successful",
        "user_id": user.id,
        "role": user.role
    }


# ==================================================
# 9. LOGOUT
# ==================================================

@app.post("/logout", tags=["Authentication"])
def logout_user(request: Request):
    user_id = request.session.get("user_id")

    request.session.clear()

    logger.info(
        "Logout successful | user_id=%s",
        user_id
    )

    return {"message": "Logout successful"}


# ==================================================
# 10. CURRENT USER PROFILE
# ==================================================

@app.get(
    "/me",
    response_model=UserResponse,
    tags=["Authentication"]
)
def get_my_profile(
    current_user: models.User = Depends(get_current_user)
):
    logger.info(
        "Profile retrieved | user_id=%s",
        current_user.id
    )

    return current_user


# ==================================================
# 11. TICKET OWNERSHIP VALIDATION
# ==================================================

def get_accessible_ticket(
    db: Session,
    ticket_id: int,
    current_user: models.User
):
    ticket = crud.get_ticket_by_id(db, ticket_id)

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


# ==================================================
# 12. CREATE TICKET
# ==================================================

@app.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=201,
    tags=["Support Tickets"]
)
def create_support_ticket(
    ticket: TicketCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_normal_user),
    ticket_service: TicketService = Depends(get_ticket_service)
):
    new_ticket = ticket_service.create_ticket(
        db,
        ticket,
        current_user.id
    )

    invalidate_ticket_cache(current_user.id)

    logger.info(
        "Ticket created | ticket_id=%s | user_id=%s",
        new_ticket.id,
        current_user.id
    )

    return new_ticket


# ==================================================
# 13. RETRIEVE TICKETS WITH CACHING
# ==================================================

@app.get(
    "/tickets",
    response_model=List[TicketResponse],
    tags=["Support Tickets"],
    summary="Retrieve tickets belonging to logged-in user"
)
def list_support_tickets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cached_tickets = get_cached_tickets(current_user.id)

    if cached_tickets is not None:
        logger.info(
            "Tickets retrieved from cache | user_id=%s",
            current_user.id
        )
        return cached_tickets

    tickets = crud.get_user_tickets(
        db,
        current_user.id
    )

    ticket_data = [
        TicketResponse.model_validate(ticket).model_dump(
            mode="json"
        )
        for ticket in tickets
    ]

    set_cached_tickets(
        current_user.id,
        ticket_data
    )

    logger.info(
        "Tickets retrieved from database | user_id=%s",
        current_user.id
    )

    return ticket_data


# ==================================================
# 14. RETRIEVE INDIVIDUAL TICKET
# ==================================================

@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"],
    summary="Retrieve an individual ticket"
)
def get_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
    ticket_service: TicketService = Depends(get_ticket_service)
):
    ticket = ticket_service.get_ticket(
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

    logger.info(
        "Ticket retrieved | ticket_id=%s | user_id=%s",
        ticket_id,
        current_user.id
    )

    return ticket


# ==================================================
# 15. UPDATE TICKET USING PUT
# ==================================================

@app.put(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"]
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

    updated_ticket = crud.update_ticket(
        db,
        ticket,
        ticket_data.model_dump()
    )

    invalidate_ticket_cache(ticket.user_id)

    logger.info(
        "Ticket PUT update successful | ticket_id=%s | user_id=%s",
        ticket_id,
        current_user.id
    )

    return updated_ticket


# ==================================================
# 16. UPDATE TICKET USING PATCH
# ==================================================

@app.patch(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Support Tickets"]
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

    updated_ticket = crud.update_ticket(
        db,
        ticket,
        update_data
    )

    invalidate_ticket_cache(ticket.user_id)

    logger.info(
        "Ticket PATCH update successful | ticket_id=%s | user_id=%s",
        ticket_id,
        current_user.id
    )

    return updated_ticket


# ==================================================
# 17. DELETE TICKET
# ==================================================

@app.delete(
    "/tickets/{ticket_id}",
    tags=["Support Tickets"]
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

    owner_id = ticket.user_id

    crud.delete_ticket(db, ticket)

    invalidate_ticket_cache(owner_id)

    logger.info(
        "Ticket deleted | ticket_id=%s | user_id=%s",
        ticket_id,
        current_user.id
    )

    return {"message": "Ticket deleted successfully"}


# ==================================================
# 18. USER DASHBOARD
# ==================================================

@app.get(
    "/dashboard",
    response_model=UserDashboardResponse,
    tags=["User Dashboard"]
)
def user_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_normal_user)
):
    tickets = (
        db.query(models.SupportTicket)
        .filter(
            models.SupportTicket.user_id == current_user.id
        )
        .order_by(models.SupportTicket.created_at.desc())
        .all()
    )

    logger.info(
        "User dashboard accessed | user_id=%s",
        current_user.id
    )

    return {
        "user_id": current_user.id,
        "user_name": current_user.name,
        "total_tickets": len(tickets),
        "open_tickets": sum(t.status == "Open" for t in tickets),
        "in_progress_tickets": sum(
            t.status == "In Progress" for t in tickets
        ),
        "resolved_tickets": sum(
            t.status == "Resolved" for t in tickets
        ),
        "recent_tickets": tickets[:5]
    }


# ==================================================
# 19. ADMIN DASHBOARD
# ==================================================

@app.get(
    "/admin/dashboard",
    response_model=AdminDashboardResponse,
    tags=["Administrator"]
)
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    total_users = db.query(models.User).count()
    tickets = db.query(models.SupportTicket).all()

    logger.info(
        "Admin dashboard accessed | admin_id=%s",
        current_user.id
    )

    return {
        "total_users": total_users,
        "total_tickets": len(tickets),
        "open_tickets": sum(t.status == "Open" for t in tickets),
        "in_progress_tickets": sum(
            t.status == "In Progress" for t in tickets
        ),
        "resolved_tickets": sum(
            t.status == "Resolved" for t in tickets
        ),
        "closed_tickets": sum(
            t.status == "Closed" for t in tickets
        )
    }


# ==================================================
# 20. ADMIN VIEW USERS
# ==================================================

@app.get(
    "/admin/users",
    response_model=List[UserResponse],
    tags=["Administrator"]
)
def admin_view_users(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    users = (
        db.query(models.User)
        .order_by(models.User.id)
        .all()
    )

    logger.info(
        "Admin retrieved users | admin_id=%s",
        current_user.id
    )

    return users


# ==================================================
# 21. ADMIN VIEW ALL TICKETS
# ==================================================

@app.get(
    "/admin/tickets",
    response_model=List[AdminTicketResponse],
    tags=["Administrator"]
)
def admin_view_tickets(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    tickets = (
        db.query(models.SupportTicket)
        .options(
            joinedload(models.SupportTicket.user)
        )
        .order_by(models.SupportTicket.id.desc())
        .all()
    )

    logger.info(
        "Admin retrieved all tickets | admin_id=%s",
        current_user.id
    )

    return tickets


# ==================================================
# 22. ADMIN VIEW INDIVIDUAL TICKET
# ==================================================

@app.get(
    "/admin/tickets/{ticket_id}",
    response_model=AdminTicketResponse,
    tags=["Administrator"]
)
def admin_view_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    ticket = crud.get_ticket_by_id(
        db,
        ticket_id
    )

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    logger.info(
        "Admin retrieved ticket | admin_id=%s | ticket_id=%s",
        current_user.id,
        ticket_id
    )

    return ticket


# ==================================================
# 23. ADMIN UPDATE TICKET
# ==================================================

@app.patch(
    "/admin/tickets/{ticket_id}",
    response_model=AdminTicketResponse,
    tags=["Administrator"]
)
def admin_update_ticket(
    ticket_id: int,
    ticket_data: AdminTicketPatch,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    ticket = crud.get_ticket_by_id(
        db,
        ticket_id
    )

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    update_data = ticket_data.model_dump(
        exclude_unset=True
    )

    updated_ticket = crud.update_ticket(
        db,
        ticket,
        update_data
    )

    invalidate_ticket_cache(ticket.user_id)

    logger.info(
        "Administrator updated ticket | admin_id=%s | ticket_id=%s",
        current_user.id,
        ticket_id
    )

    return updated_ticket


# ==================================================
# 24. ADMIN DELETE TICKET
# ==================================================

@app.delete(
    "/admin/tickets/{ticket_id}",
    tags=["Administrator"]
)
def admin_delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin)
):
    ticket = crud.get_ticket_by_id(
        db,
        ticket_id
    )

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    owner_id = ticket.user_id

    crud.delete_ticket(db, ticket)

    invalidate_ticket_cache(owner_id)

    logger.info(
        "Administrator deleted ticket | admin_id=%s | ticket_id=%s",
        current_user.id,
        ticket_id
    )

    return {
        "message": "Ticket deleted successfully by administrator"
    }
from sqlalchemy.orm import Session

import models
import schemas

from auth import hash_password


def get_user_by_email(db: Session, email: str):

    return (
        db.query(models.User)
        .filter(models.User.email == email)
        .first()
    )


def create_user(
    db: Session,
    user: schemas.UserRegister
):

    hashed_password = hash_password(user.password)

    new_user = models.User(
        name=user.name,
        email=user.email,
        password=hashed_password,
        role="user",
        is_active=True
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()
        raise

    return new_user

# ==================================================
# SUPPORT TICKET CRUD OPERATIONS
# ==================================================


def create_ticket(
    db: Session,
    ticket: schemas.TicketCreate,
    user_id: int
):
    new_ticket = models.SupportTicket(
        **ticket.model_dump(),
        user_id=user_id
    )

    db.add(new_ticket)

    try:
        db.commit()
        db.refresh(new_ticket)

    except Exception:
        db.rollback()
        raise

    return new_ticket


def get_user_tickets(
    db: Session,
    user_id: int
):
    return (
        db.query(models.SupportTicket)
        .filter(models.SupportTicket.user_id == user_id)
        .order_by(models.SupportTicket.id.desc())
        .all()
    )


def get_ticket_by_id(
    db: Session,
    ticket_id: int
):
    return (
        db.query(models.SupportTicket)
        .filter(models.SupportTicket.id == ticket_id)
        .first()
    )


def update_ticket(
    db: Session,
    ticket: models.SupportTicket,
    update_data: dict
):
    for field, value in update_data.items():
        setattr(ticket, field, value)

    try:
        db.commit()
        db.refresh(ticket)

    except Exception:
        db.rollback()
        raise

    return ticket


def delete_ticket(
    db: Session,
    ticket: models.SupportTicket
):
    db.delete(ticket)

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise

    return True
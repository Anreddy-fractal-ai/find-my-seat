from sqlalchemy.orm import Session

import crud
import schemas


# ==================================================
# TICKET SERVICE
# ==================================================

class TicketService:

    def get_ticket(
        self,
        db: Session,
        ticket_id: int
    ):
        return crud.get_ticket_by_id(
            db,
            ticket_id
        )

    def create_ticket(
        self,
        db: Session,
        ticket: schemas.TicketCreate,
        user_id: int
    ):
        return crud.create_ticket(
            db,
            ticket,
            user_id
        )


# ==================================================
# FASTAPI DEPENDENCY
# ==================================================

def get_ticket_service():
    return TicketService()
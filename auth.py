import bcrypt

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

import models

from database import get_db


# --------------------------------------------------
# Password hashing
# --------------------------------------------------

def hash_password(password: str) -> str:

    password_bytes = password.encode("utf-8")

    hashed_password = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed_password.decode("utf-8")


# --------------------------------------------------
# Password verification
# --------------------------------------------------

def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# Get authenticated user
# --------------------------------------------------

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):

    user_id = request.session.get("user_id")
    session_role = request.session.get("role")

    if not user_id or session_role not in ("user", "admin"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if not user or not user.is_active:
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    if user.role != session_role:
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    return user


# --------------------------------------------------
# Normal user authorization
# --------------------------------------------------

def require_normal_user(
    current_user: models.User = Depends(get_current_user)
):

    if current_user.role != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource"
        )

    return current_user


# --------------------------------------------------
# Administrator authorization
# --------------------------------------------------

def require_admin(
    current_user: models.User = Depends(get_current_user)
):

    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource"
        )

    return current_user
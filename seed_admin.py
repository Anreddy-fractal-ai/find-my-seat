import os
import getpass

from dotenv import load_dotenv
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal, Base, engine
from models import User
from auth import hash_password


load_dotenv()


def create_admin():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        print("\n===== ADMIN ACCOUNT SETUP =====\n")

        name = input("Enter administrator name: ").strip()
        email = input("Enter administrator email: ").strip().lower()

        password = getpass.getpass(
            "Enter administrator password: "
        )

        if not name:
            print("Error: Administrator name cannot be empty")
            return

        if not email:
            print("Error: Administrator email cannot be empty")
            return

        if len(password) < 8 or len(password.encode("utf-8")) > 72:
            print("Error: Password must contain at least 8 characters and at most 72 bytes")
            return

        existing_user = (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

        if existing_user:
            print("Error: Email already registered")
            return

        admin = User(
            name=name,
            email=email,
            password=hash_password(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()

        print("\nAdministrator account created successfully!")
        print("Administrator ID:", admin.id)
        print("Administrator email:", admin.email)

    except SQLAlchemyError:
        db.rollback()
        print("Administrator setup failed due to a database error")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
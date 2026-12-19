# ==================================================
# BASIC TESTCLIENT VERIFICATION
# ==================================================

def test_application_home(client):

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "running"

    assert (
        data["message"]
        == "Welcome to Online Support Ticket Management System"
    )


def test_health_check(client):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"

from unittest.mock import MagicMock

from fastapi import HTTPException

import crud
import models

from auth import hash_password
from database import get_db
from main import app


def create_test_user(db_session):

    user = models.User(
        name="Test User",
        email="testuser@example.com",
        password=hash_password("Support@123"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def login_test_user(client):

    response = client.post(
        "/login",
        json={
            "email": "testuser@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 200


def create_test_ticket(client):

    response = client.post(
        "/tickets",
        json={
            "title": "Test ticket",
            "description": "Testing exception handling",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert response.status_code == 201

    return response.json()["id"]


# ==================================================
# E01 - DATABASE FAILURE DURING CREATION
# ==================================================

def test_e01_database_failure_during_creation(
    client,
    db_session,
    monkeypatch
):

    create_test_user(db_session)
    login_test_user(client)

    mocked_create = MagicMock(
        side_effect=RuntimeError("Simulated database failure")
    )

    monkeypatch.setattr(
        crud,
        "create_ticket",
        mocked_create
    )

    response = client.post(
        "/tickets",
        json={
            "title": "Database failure test",
            "description": "Controlled exception",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "An unexpected error occurred"
    )

    mocked_create.assert_called_once()


# ==================================================
# E02 - DATABASE FAILURE DURING RETRIEVAL
# ==================================================

def test_e02_database_failure_during_retrieval(
    client,
    db_session,
    monkeypatch
):

    create_test_user(db_session)
    login_test_user(client)

    mocked_get = MagicMock(
        side_effect=RuntimeError("Simulated retrieval failure")
    )

    monkeypatch.setattr(
        crud,
        "get_user_tickets",
        mocked_get
    )

    response = client.get("/tickets")

    assert response.status_code == 500

    mocked_get.assert_called_once()


# ==================================================
# E03 - UNEXPECTED EXCEPTION DURING UPDATE
# ==================================================

def test_e03_unexpected_exception_during_update(
    client,
    db_session,
    monkeypatch
):

    create_test_user(db_session)
    login_test_user(client)

    ticket_id = create_test_ticket(client)

    mocked_update = MagicMock(
        side_effect=RuntimeError("Simulated update failure")
    )

    monkeypatch.setattr(
        crud,
        "update_ticket",
        mocked_update
    )

    response = client.patch(
        "/tickets/{}".format(ticket_id),
        json={"priority": "High"}
    )

    assert response.status_code == 500

    mocked_update.assert_called_once()


# ==================================================
# E04 - UNEXPECTED EXCEPTION DURING DELETION
# ==================================================

def test_e04_unexpected_exception_during_deletion(
    client,
    db_session,
    monkeypatch
):

    create_test_user(db_session)
    login_test_user(client)

    ticket_id = create_test_ticket(client)

    mocked_delete = MagicMock(
        side_effect=RuntimeError("Simulated deletion failure")
    )

    monkeypatch.setattr(
        crud,
        "delete_ticket",
        mocked_delete
    )

    response = client.delete(
        "/tickets/{}".format(ticket_id)
    )

    assert response.status_code == 500

    mocked_delete.assert_called_once()


# ==================================================
# E05 - MOCKED DEPENDENCY EXCEPTION
# ==================================================

def test_e05_mocked_dependency_exception(
    client,
    db_session
):

    create_test_user(db_session)
    login_test_user(client)

    def failing_dependency():

        raise RuntimeError(
            "Controlled dependency failure"
        )

    app.dependency_overrides[get_db] = failing_dependency

    try:

        response = client.get("/tickets")

        assert response.status_code == 500

        assert response.json()["detail"] == (
            "An unexpected error occurred"
        )

    finally:

        app.dependency_overrides.clear()


# ==================================================
# E06 - DATABASE DEPENDENCY FAILURE
# ==================================================

def test_e06_database_dependency_failure(
    client,
    db_session
):

    create_test_user(db_session)
    login_test_user(client)

    def failing_database():

        raise RuntimeError(
            "Simulated database dependency failure"
        )

    app.dependency_overrides[get_db] = failing_database

    try:

        response = client.get("/tickets")

        assert response.status_code == 500

        assert response.json()["detail"] == (
            "An unexpected error occurred"
        )

    finally:

        app.dependency_overrides.clear()
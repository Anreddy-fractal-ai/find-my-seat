from datetime import datetime
from unittest.mock import MagicMock

import models

from auth import hash_password
from main import app
from ticket_service import get_ticket_service


# ==================================================
# HELPER: CREATE TEST USER
# ==================================================

def create_test_user(db_session):

    user = models.User(
        name="Mock Test User",
        email="mockuser@example.com",
        password=hash_password("Support@123"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


# ==================================================
# HELPER: LOGIN
# ==================================================

def login_test_user(client):

    response = client.post(
        "/login",
        json={
            "email": "mockuser@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 200


# ==================================================
# HELPER: SAMPLE TICKET
# ==================================================

def sample_ticket(user_id, ticket_id=101):

    return models.SupportTicket(
        id=ticket_id,
        title="Mocked ticket",
        description="Mocking test description",
        category="Technical",
        priority="Medium",
        status="Open",
        user_id=user_id,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


# ==================================================
# MOCK 1: GET SUCCESS
# ==================================================

def test_mock_get_success(client, db_session):

    user = create_test_user(db_session)
    login_test_user(client)

    mocked_service = MagicMock()

    mocked_service.get_ticket.return_value = sample_ticket(
        user.id
    )

    app.dependency_overrides[get_ticket_service] = (
        lambda: mocked_service
    )

    try:
        response = client.get("/tickets/101")

        assert response.status_code == 200

        data = response.json()

        assert data["id"] == 101
        assert data["title"] == "Mocked ticket"
        assert data["user_id"] == user.id

        mocked_service.get_ticket.assert_called_once()

    finally:
        app.dependency_overrides.pop(
            get_ticket_service,
            None
        )


# ==================================================
# MOCK 2: GET NOT FOUND
# ==================================================

def test_mock_get_not_found(client, db_session):

    create_test_user(db_session)
    login_test_user(client)

    mocked_service = MagicMock()

    mocked_service.get_ticket.return_value = None

    app.dependency_overrides[get_ticket_service] = (
        lambda: mocked_service
    )

    try:
        response = client.get("/tickets/999")

        assert response.status_code == 404

        assert response.json()["detail"] == (
            "Ticket not found"
        )

        mocked_service.get_ticket.assert_called_once()

    finally:
        app.dependency_overrides.pop(
            get_ticket_service,
            None
        )


# ==================================================
# MOCK 3: POST CREATION
# ==================================================

def test_mock_post_creation(client, db_session):

    user = create_test_user(db_session)
    login_test_user(client)

    mocked_service = MagicMock()

    mocked_service.create_ticket.return_value = sample_ticket(
        user.id,
        ticket_id=102
    )

    app.dependency_overrides[get_ticket_service] = (
        lambda: mocked_service
    )

    try:
        response = client.post(
            "/tickets",
            json={
                "title": "Mocked ticket",
                "description": "Mocking test description",
                "category": "Technical",
                "priority": "Medium"
            }
        )

        assert response.status_code == 201

        data = response.json()

        assert data["id"] == 102
        assert data["title"] == "Mocked ticket"
        assert data["user_id"] == user.id

        mocked_service.create_ticket.assert_called_once()

    finally:
        app.dependency_overrides.pop(
            get_ticket_service,
            None
        )


# ==================================================
# MOCK 4: CONTROLLED EXCEPTION
# ==================================================

def test_mock_exception(client, db_session):

    create_test_user(db_session)
    login_test_user(client)

    mocked_service = MagicMock()

    mocked_service.get_ticket.side_effect = RuntimeError(
        "Controlled mocked exception"
    )

    app.dependency_overrides[get_ticket_service] = (
        lambda: mocked_service
    )

    try:
        response = client.get("/tickets/101")

        assert response.status_code == 500

        assert response.json()["detail"] == (
            "An unexpected error occurred"
        )

        mocked_service.get_ticket.assert_called_once()

    finally:
        app.dependency_overrides.pop(
            get_ticket_service,
            None
        )
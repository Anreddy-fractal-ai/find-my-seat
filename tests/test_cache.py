import time

import pytest

from unittest.mock import patch

import models

from auth import hash_password

from cache import (
    ticket_cache,
    get_cached_tickets,
    set_cached_tickets,
    invalidate_ticket_cache,
)


# ==================================================
# RESET CACHE BEFORE AND AFTER EACH TEST
# ==================================================

@pytest.fixture(autouse=True)
def clear_cache():

    ticket_cache.clear()

    yield

    ticket_cache.clear()


# ==================================================
# TEST 1: CACHE MISS AND SET
# ==================================================

def test_cache_miss_and_set():

    user_id = 1

    result = get_cached_tickets(user_id)

    assert result is None

    tickets = [
        {
            "id": 1,
            "title": "Test Ticket"
        }
    ]

    set_cached_tickets(user_id, tickets)

    cached_result = get_cached_tickets(user_id)

    assert cached_result == tickets


# ==================================================
# TEST 2: CACHE HIT
# ==================================================

def test_cache_hit():

    user_id = 1

    tickets = [
        {
            "id": 1,
            "title": "Cached Ticket"
        }
    ]

    set_cached_tickets(user_id, tickets)

    result = get_cached_tickets(user_id)

    assert result is not None
    assert result[0]["title"] == "Cached Ticket"


# ==================================================
# TEST 3: CACHE EXPIRY
# ==================================================

def test_cache_expiry():

    user_id = 1

    set_cached_tickets(
        user_id,
        [{"id": 1}]
    )

    ticket_cache[user_id]["expires_at"] = (
        time.monotonic() - 1
    )

    result = get_cached_tickets(user_id)

    assert result is None


# ==================================================
# TEST 4: CACHE INVALIDATION
# ==================================================

def test_cache_invalidation():

    user_id = 1

    set_cached_tickets(
        user_id,
        [{"id": 1}]
    )

    invalidate_ticket_cache(user_id)

    assert get_cached_tickets(user_id) is None


# ==================================================
# TEST 5: USER CACHE ISOLATION
# ==================================================

def test_cache_user_isolation():

    set_cached_tickets(
        1,
        [{"id": 101, "title": "User 1 Ticket"}]
    )

    set_cached_tickets(
        2,
        [{"id": 202, "title": "User 2 Ticket"}]
    )

    user1_tickets = get_cached_tickets(1)
    user2_tickets = get_cached_tickets(2)

    assert user1_tickets[0]["id"] == 101
    assert user2_tickets[0]["id"] == 202

    assert user1_tickets != user2_tickets


# ==================================================
# TEST 6: CACHE DATA PROTECTION
# ==================================================

def test_cache_data_protection():

    user_id = 1

    original_tickets = [
        {
            "id": 1,
            "title": "Original Ticket"
        }
    ]

    set_cached_tickets(
        user_id,
        original_tickets
    )

    cached_tickets = get_cached_tickets(user_id)

    cached_tickets[0]["title"] = "Modified Ticket"

    fresh_result = get_cached_tickets(user_id)

    assert fresh_result[0]["title"] == "Original Ticket"


# ==================================================
# TEST 7: CACHE INVALIDATION AFTER TICKET CREATION
# ==================================================

def test_cache_invalidation_after_creation(
    client,
    db_session
):

    user = models.User(
        name="Cache User",
        email="cacheuser@example.com",
        password=hash_password("Support@123"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()

    login_response = client.post(
        "/login",
        json={
            "email": "cacheuser@example.com",
            "password": "Support@123"
        }
    )

    assert login_response.status_code == 200

    first_response = client.get("/tickets")

    assert first_response.status_code == 200

    create_response = client.post(
        "/tickets",
        json={
            "title": "Cache Creation Test",
            "description": "Testing cache invalidation",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert create_response.status_code == 201

    second_response = client.get("/tickets")

    assert second_response.status_code == 200

    assert len(second_response.json()) == 1


# ==================================================
# TEST 8: CACHE INVALIDATION AFTER PATCH
# ==================================================

def test_cache_invalidation_after_patch(
    client,
    db_session
):

    user = models.User(
        name="Patch User",
        email="patchuser@example.com",
        password=hash_password("Support@123"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()

    client.post(
        "/login",
        json={
            "email": "patchuser@example.com",
            "password": "Support@123"
        }
    )

    create_response = client.post(
        "/tickets",
        json={
            "title": "Patch Cache Test",
            "description": "Original description",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    client.get("/tickets")

    patch_response = client.patch(
        "/tickets/{}".format(ticket_id),
        json={"priority": "High"}
    )

    assert patch_response.status_code == 200

    response = client.get("/tickets")

    assert response.status_code == 200

    assert response.json()[0]["priority"] == "High"


# ==================================================
# TEST 9: CACHE INVALIDATION AFTER DELETE
# ==================================================

def test_cache_invalidation_after_delete(
    client,
    db_session
):

    user = models.User(
        name="Delete User",
        email="deleteuser@example.com",
        password=hash_password("Support@123"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()

    client.post(
        "/login",
        json={
            "email": "deleteuser@example.com",
            "password": "Support@123"
        }
    )

    create_response = client.post(
        "/tickets",
        json={
            "title": "Delete Cache Test",
            "description": "Ticket to delete",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert create_response.status_code == 201

    ticket_id = create_response.json()["id"]

    client.get("/tickets")

    delete_response = client.delete(
        "/tickets/{}".format(ticket_id)
    )

    assert delete_response.status_code == 200

    response = client.get("/tickets")

    assert response.status_code == 200

    assert response.json() == []
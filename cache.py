import time
from threading import Lock

from logging_config import logger


# ==================================================
# CACHE CONFIGURATION
# ==================================================

CACHE_TTL = 60

ticket_cache = {}

cache_lock = Lock()


# ==================================================
# GET CACHED TICKETS
# ==================================================

def get_cached_tickets(user_id):

    with cache_lock:

        cache_entry = ticket_cache.get(user_id)

        if cache_entry is None:

            logger.info(
                "Cache MISS | user_id=%s",
                user_id
            )

            return None

        if time.monotonic() >= cache_entry["expires_at"]:

            ticket_cache.pop(user_id, None)

            logger.info(
                "Cache EXPIRED | user_id=%s",
                user_id
            )

            return None

        logger.info(
            "Cache HIT | user_id=%s",
            user_id
        )

        return [
            ticket.copy()
            for ticket in cache_entry["tickets"]
        ]


# ==================================================
# SAVE TICKETS TO CACHE
# ==================================================

def set_cached_tickets(user_id, tickets):

    with cache_lock:

        ticket_cache[user_id] = {
            "tickets": [
                ticket.copy()
                for ticket in tickets
            ],
            "expires_at": time.monotonic() + CACHE_TTL
        }

    logger.info(
        "Cache SET | user_id=%s",
        user_id
    )


# ==================================================
# INVALIDATE USER CACHE
# ==================================================

def invalidate_ticket_cache(user_id):

    with cache_lock:

        ticket_cache.pop(user_id, None)

    logger.info(
        "Cache INVALIDATED | user_id=%s",
        user_id
    )
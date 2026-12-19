import os

os.environ["APP_ENV"] = "testing"

import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db

from main import app

import models


# ==================================================
# TEST DATABASE CONFIGURATION
# ==================================================

TEST_DATABASE_URL = "sqlite://"


test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={
        "check_same_thread": False
    },
    poolclass=StaticPool
)


@event.listens_for(test_engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()

    cursor.execute("PRAGMA foreign_keys=ON")

    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# ==================================================
# PYTEST DATABASE FIXTURE
# ==================================================

@pytest.fixture
def db_session():

    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db

    finally:
        db.close()

        Base.metadata.drop_all(bind=test_engine)


# ==================================================
# FASTAPI TESTCLIENT FIXTURE
# ==================================================

@pytest.fixture
def client(db_session):

    def override_get_db():

        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=False ) as test_client:

        yield test_client

    app.dependency_overrides.clear()
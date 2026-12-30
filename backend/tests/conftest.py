"""API tests run against an in-memory SQLite database, so no PostgreSQL is needed to run pytest."""
import os

os.environ.setdefault("JWT_SECRET", "test-only-secret-that-is-long-enough-for-hs256-signing-0123456789")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_student(client, email="a@example.com", name="Ayesha Khan"):
    """Signs up and returns the auth header."""
    r = client.post("/auth/signup", json={"full_name": name, "email": email, "password": "Str0ng!Pass1",
                                          "confirm_password": "Str0ng!Pass1", "privacy_accepted": True,
                                          "research_consent": False})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def auth(client):
    return make_student(client)

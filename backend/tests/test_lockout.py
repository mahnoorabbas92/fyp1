from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db import get_db
from app.main import app
from app.models import Student
from tests.conftest import make_student

EMAIL = "a@example.com"
RIGHT = "Str0ng!Pass1"
WRONG = "Wr0ng!Pass1"


def login(client, password):
    return client.post("/auth/login", json={"email": EMAIL, "password": password})


def fail(client, times):
    for _ in range(times):
        assert login(client, WRONG).status_code == 401


def test_four_failures_still_allow_login(client):
    make_student(client)
    fail(client, 4)
    assert login(client, RIGHT).status_code == 200


def test_five_failures_lock_the_account(client):
    make_student(client)
    fail(client, 5)
    assert login(client, RIGHT).status_code == 429


def test_successful_login_resets_the_count(client):
    make_student(client)
    fail(client, 4)
    assert login(client, RIGHT).status_code == 200
    fail(client, 4)
    assert login(client, RIGHT).status_code == 200


def test_expired_lock_allows_login(client):
    make_student(client)
    fail(client, 5)

    session = app.dependency_overrides[get_db]()
    db = next(session)
    student = db.scalar(select(Student).where(Student.email == EMAIL))
    student.locked_until = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    session.close()

    assert login(client, RIGHT).status_code == 200
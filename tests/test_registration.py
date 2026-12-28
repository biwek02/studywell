import re

import pytest

from app import create_app
from app.auth.models import User
from app.extensions import db
from config import Config


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setattr(Config, "SECRET_KEY", "local-test-key")
    monkeypatch.setattr(Config, "ENABLE_SELF_REGISTRATION", True)
    monkeypatch.setattr(Config, "OWNERSHIP_READY", True)
    app = create_app()
    app.testing = True
    with app.app_context():
        yield app.test_client()
        db.session.remove()
        db.engine.dispose()


def register(client, **overrides):
    path = "/auth/register"
    page = client.get(path).text
    token = re.search(r'name="csrf_token"\s+value="([^"]+)"', page)[1]
    data = dict(username="Test_Student", display_name="Test Student",
                password="sample passphrase", confirm_password="sample passphrase",
                csrf_token=token)
    data.update(overrides)
    return client.post(path, data=data)


def test_idle_disconnect(client):
    # Simulate the server closing a connection after its return to the pool.
    with db.engine.connect() as conn:
        idle = conn.connection.driver_connection
    idle.close()
    response = register(client)
    assert response.status_code == 302
    assert response.location == "/auth/login"
    user = User.query.one()
    assert user.username == "test_student"
    assert user.check_password("sample passphrase")


def test_registration_retry(client):
    response = register(client, confirm_password="incorrect confirmation")
    assert "Passwords do not match" in response.text
    assert 'value="Test_Student"' in response.text
    assert "sample passphrase" not in response.text
    assert register(client).status_code == 302
    assert register(client, username="test_student").status_code == 200
    assert User.query.count() == 1


def test_sign_in_after_registration(client):
    page = client.get(register(client).location).text
    token = re.search(r'name="csrf_token"\s+value="([^"]+)"', page)[1]
    response = client.post("/auth/login", data={
        "username": "test_student", "password": "sample passphrase",
        "csrf_token": token,
    })
    assert response.status_code == 302
    assert response.location == "/"
    assert "Student Dashboard" in client.get("/").text

import pytest
from config import TestConfig
from app import create_app
from app.models import db, User
from app.utils.auth import hash_password


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Test Owner",
            "company_name": "Test Corp",
            "email": "owner@testcorp.com",
            "password": "Password123",
        },
    )
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def second_auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Other Owner",
            "company_name": "Other Corp",
            "email": "other@othercorp.com",
            "password": "Password123",
        },
    )
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

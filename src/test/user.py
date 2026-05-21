from datetime import datetime, timezone
from pathlib import Path
import sys
import types
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

fake_db_module = types.ModuleType("src.db")


async def get_async_db_session():
    yield object()


fake_db_module.get_async_db_session = get_async_db_session
sys.modules["src.db"] = fake_db_module

fake_service_module = types.ModuleType("src.user.services.user")

async def _not_configured(*args, **kwargs):
    raise NotImplementedError("Test stub was not configured")


fake_service_module.create_user_service = _not_configured
fake_service_module.list_users_service = _not_configured
fake_service_module.retrieve_user_service = _not_configured
fake_service_module.update_user_service = _not_configured
sys.modules["src.user.services.user"] = fake_service_module

from src.user.routes import schemas
from src.user.routes import user as user_routes

API_USER_PATH = "/api/v1/user"
NOW = datetime(2026, 5, 21, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def client():
    app = FastAPI()
    app.include_router(user_routes.router, prefix=API_USER_PATH)
    with TestClient(app) as test_client:
        yield test_client


class TestCREATE:
    def test_success(self, client, monkeypatch):
        user_id = uuid4()

        async def create_user_service(db, *, request_data):
            return schemas.CreateUserResponse(
                id=user_id,
                email=request_data.email,
                name=request_data.name,
                created_at=NOW,
                updated_at=NOW,
            )

        monkeypatch.setattr(user_routes, "create_user_service", create_user_service)

        response = client.post(
            API_USER_PATH,
            json={"email": "alice@example.com", "name": "Alice"},
        )
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user_id),
            "email": "alice@example.com",
            "name": "Alice",
            "created_at": "2026-05-21T12:00:00Z",
            "updated_at": "2026-05-21T12:00:00Z",
        }

    def test_validation_failure(self, client):
        response = client.post(
            API_USER_PATH,
            json={"email": "alice@example.com"},
        )
        assert response.status_code == 422

    def test_duplicate_data(self, client, monkeypatch):
        async def create_user_service(db, *, request_data):
            raise HTTPException(status_code=409, detail="User already exists")

        monkeypatch.setattr(user_routes, "create_user_service", create_user_service)

        response = client.post(
            API_USER_PATH,
            json={"email": "alice@example.com", "name": "Alice"},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "User already exists"}


class TestREAD:
    def test_retrieve_all(self, client, monkeypatch):
        first_user_id = uuid4()
        second_user_id = uuid4()

        async def list_users_service(db):
            return schemas.ListUsersResponse(
                count=2,
                items=[
                    schemas.ListUsersResponseItem(
                        id=second_user_id,
                        email="second@example.com",
                        name="Second",
                        created_at=NOW,
                        updated_at=NOW,
                    ),
                    schemas.ListUsersResponseItem(
                        id=first_user_id,
                        email="first@example.com",
                        name="First",
                        created_at=NOW,
                        updated_at=NOW,
                    ),
                ],
            )

        monkeypatch.setattr(user_routes, "list_users_service", list_users_service)

        response = client.get(API_USER_PATH)
        assert response.status_code == 200
        assert response.json() == {
            "count": 2,
            "items": [
                {
                    "id": str(second_user_id),
                    "email": "second@example.com",
                    "name": "Second",
                    "created_at": "2026-05-21T12:00:00Z",
                    "updated_at": "2026-05-21T12:00:00Z",
                },
                {
                    "id": str(first_user_id),
                    "email": "first@example.com",
                    "name": "First",
                    "created_at": "2026-05-21T12:00:00Z",
                    "updated_at": "2026-05-21T12:00:00Z",
                },
            ],
        }

    def test_retrieve_by_id(self, client, monkeypatch):
        user_id = uuid4()

        async def retrieve_user_service(db, *, user_id):
            return schemas.RetrieveUserResponse(
                id=user_id,
                email="bob@example.com",
                name="Bob",
                created_at=NOW,
                updated_at=NOW,
            )

        monkeypatch.setattr(user_routes, "retrieve_user_service", retrieve_user_service)

        response = client.get(f"{API_USER_PATH}/{user_id}")
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user_id),
            "email": "bob@example.com",
            "name": "Bob",
            "created_at": "2026-05-21T12:00:00Z",
            "updated_at": "2026-05-21T12:00:00Z",
        }

    def test_not_found(self, client, monkeypatch):
        async def retrieve_user_service(db, *, user_id):
            raise HTTPException(status_code=404, detail="User not found")

        monkeypatch.setattr(user_routes, "retrieve_user_service", retrieve_user_service)

        response = client.get(f"{API_USER_PATH}/{uuid4()}")
        assert response.status_code == 404
        assert response.json() == {"detail": "User not found"}


class TestUPDATE:
    def test_full_update(self, client, monkeypatch):
        user_id = uuid4()

        async def update_user_service(db, *, user_id, request_data):
            return schemas.UpdateUserResponse(
                id=user_id,
                email=request_data.email,
                name=request_data.name,
                created_at=NOW,
                updated_at=NOW,
            )

        monkeypatch.setattr(user_routes, "update_user_service", update_user_service)

        response = client.put(
            f"{API_USER_PATH}/{user_id}",
            json={"email": "carol2@example.com", "name": "Carol 2"},
        )
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user_id),
            "email": "carol2@example.com",
            "name": "Carol 2",
            "created_at": "2026-05-21T12:00:00Z",
            "updated_at": "2026-05-21T12:00:00Z",
        }

    def test_partial_update(self, client):
        response = client.put(
            f"{API_USER_PATH}/{uuid4()}",
            json={"email": "partial@example.com"},
        )
        assert response.status_code == 422

    def test_invalid_id(self, client, monkeypatch):
        async def update_user_service(db, *, user_id, request_data):
            raise HTTPException(status_code=404, detail="User not found")

        monkeypatch.setattr(user_routes, "update_user_service", update_user_service)

        response = client.put(
            f"{API_USER_PATH}/{uuid4()}",
            json={"email": "missing@example.com", "name": "Missing"},
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "User not found"}

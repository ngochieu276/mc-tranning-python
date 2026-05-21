from datetime import datetime, timezone
from pathlib import Path
import sys
import types
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import DateTime, MetaData
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase



fake_db_module = types.ModuleType("src.db")


async def get_async_db_session():
    yield object()


class Base(AsyncAttrs, DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_`%(constraint_name)s`",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {
        datetime: DateTime(timezone=True),
    }


fake_db_module.Base = Base
fake_db_module.get_async_db_session = get_async_db_session
sys.modules["src.db"] = fake_db_module

from src.user.routes import schemas
from src.user.routes import user as user_routes
from src.user import models

API_USER_PATH = "/api/v1/user"
NOW = datetime(2026, 5, 21, 12, 0, tzinfo=timezone.utc)


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one(self):
        return self._value


class _ScalarOneOrNoneResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _ScalarsResult:
    def __init__(self, values):
        self._values = values

    def all(self):
        return list(self._values)


class _ScalarsWrapper:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return _ScalarsResult(self._values)


class FakeAsyncSession:
    def __init__(self):
        self._store = {}
        self._pending_adds = []
        self._duplicate_email = None

    def reset(self):
        self._store.clear()
        self._pending_adds.clear()
        self._duplicate_email = None

    def seed_user(self, *, user_id=None, email: str, name: str):
        user = models.User(email=email, name=name)
        user.id = user_id or uuid4()
        user.created_at = NOW
        user.updated_at = NOW
        user.deleted_at = None
        self._store[user.id] = user
        return user

    def add(self, instance):
        self._pending_adds.append(instance)

    async def commit(self):
        for instance in self._pending_adds:
            if self._duplicate_email is not None and instance.email == self._duplicate_email:
                raise HTTPException(status_code=409, detail="User already exists")

            for stored_user in self._store.values():
                if stored_user.email == instance.email:
                    raise HTTPException(status_code=409, detail="User already exists")

            if getattr(instance, "id", None) is None:
                instance.id = uuid4()
            if getattr(instance, "created_at", None) is None:
                instance.created_at = NOW
            instance.updated_at = NOW
            instance.deleted_at = None
            self._store[instance.id] = instance

        self._pending_adds.clear()

        for instance in self._store.values():
            if getattr(instance, "updated_at", None) is None:
                instance.updated_at = NOW

    async def refresh(self, instance):
        return None

    def _extract_user_id(self, stmt):
        whereclause = getattr(stmt, "whereclause", None)
        if whereclause is None:
            return None

        clauses = list(getattr(whereclause, "clauses", (whereclause,)))
        for clause in clauses:
            left = getattr(clause, "left", None)
            right = getattr(clause, "right", None)
            if left is None or right is None:
                continue
            if getattr(left, "key", None) != "id":
                continue
            value = getattr(right, "value", None)
            if value is not None:
                return value
        return None

    async def execute(self, stmt):
        stmt_text = str(stmt).lower()

        if "count(" in stmt_text:
            count = sum(
                1 for user in self._store.values() if getattr(user, "deleted_at", None) is None
            )
            return _ScalarResult(count)

        user_id = self._extract_user_id(stmt)
        if user_id is not None:
            user = self._store.get(user_id)
            if user is not None and getattr(user, "deleted_at", None) is not None:
                user = None
            return _ScalarOneOrNoneResult(user)

        users = [
            user
            for user in self._store.values()
            if getattr(user, "deleted_at", None) is None
        ]
        users.sort(key=lambda user: user.created_at, reverse=True)
        return _ScalarsWrapper(users)


@pytest.fixture()
def client():
    fake_db = FakeAsyncSession()

    async def override_get_async_db_session():
        yield fake_db

    app = FastAPI()
    app.include_router(user_routes.router, prefix=API_USER_PATH)
    app.dependency_overrides[user_routes.get_async_db_session] = override_get_async_db_session
    with TestClient(app) as test_client:
        yield test_client, fake_db


class TestCREATE:
    def test_success(self, client):
        test_client, _ = client

        response = test_client.post(
            API_USER_PATH,
            json={"email": "alice@example.com", "name": "Alice"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["email"] == "alice@example.com"
        assert payload["name"] == "Alice"
        assert "id" in payload
        assert payload["created_at"] == "2026-05-21T12:00:00Z"
        assert payload["updated_at"] == "2026-05-21T12:00:00Z"

    def test_validation_failure(self, client):
        test_client, _ = client

        response = test_client.post(
            API_USER_PATH,
            json={"email": "alice@example.com"},
        )
        assert response.status_code == 422

    def test_duplicate_data(self, client):
        test_client, fake_db = client
        fake_db.seed_user(email="alice@example.com", name="Alice")

        response = test_client.post(
            API_USER_PATH,
            json={"email": "alice@example.com", "name": "Alice"},
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "User already exists"}


class TestREAD:
    def test_retrieve_all(self, client):
        test_client, fake_db = client
        first_user = fake_db.seed_user(email="first@example.com", name="First")
        second_user = fake_db.seed_user(email="second@example.com", name="Second")

        response = test_client.get(API_USER_PATH)
        assert response.status_code == 200
        assert response.json() == {
            "count": 2,
            "items": [
                {
                    "id": str(second_user.id),
                    "email": "second@example.com",
                    "name": "Second",
                    "created_at": "2026-05-21T12:00:00Z",
                    "updated_at": "2026-05-21T12:00:00Z",
                },
                {
                    "id": str(first_user.id),
                    "email": "first@example.com",
                    "name": "First",
                    "created_at": "2026-05-21T12:00:00Z",
                    "updated_at": "2026-05-21T12:00:00Z",
                },
            ],
        }

    def test_retrieve_by_id(self, client):
        test_client, fake_db = client
        user = fake_db.seed_user(email="bob@example.com", name="Bob")

        response = test_client.get(f"{API_USER_PATH}/{user.id}")
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user.id),
            "email": "bob@example.com",
            "name": "Bob",
            "created_at": "2026-05-21T12:00:00Z",
            "updated_at": "2026-05-21T12:00:00Z",
        }

    def test_not_found(self, client):
        test_client, _ = client

        response = test_client.get(f"{API_USER_PATH}/{uuid4()}")
        assert response.status_code == 404
        assert response.json() == {"detail": "User not found"}


class TestUPDATE:
    def test_full_update(self, client):
        test_client, fake_db = client
        user = fake_db.seed_user(email="carol@example.com", name="Carol")

        response = test_client.put(
            f"{API_USER_PATH}/{user.id}",
            json={"email": "carol2@example.com", "name": "Carol 2"},
        )
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user.id),
            "email": "carol2@example.com",
            "name": "Carol 2",
            "created_at": "2026-05-21T12:00:00Z",
            "updated_at": "2026-05-21T12:00:00Z",
        }

    def test_partial_update(self, client):
        test_client, _ = client

        response = test_client.put(
            f"{API_USER_PATH}/{uuid4()}",
            json={"email": "partial@example.com"},
        )
        assert response.status_code == 422

    def test_invalid_id(self, client):
        test_client, _ = client

        response = test_client.put(
            f"{API_USER_PATH}/{uuid4()}",
            json={"email": "missing@example.com", "name": "Missing"},
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "User not found"}

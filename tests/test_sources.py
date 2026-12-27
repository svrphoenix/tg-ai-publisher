import asyncio
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.db import get_session
from app.main import app
from app.models import Base


class SourceTestClient(TestClient):
    database_path: Path


@pytest.fixture
def client(tmp_path: Path) -> Iterator[SourceTestClient]:
    database_path = tmp_path / "sources.sqlite"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}", poolclass=NullPool
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    tables_created = False

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async def override_session():
        nonlocal tables_created
        if not tables_created:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            tables_created = True

        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        with SourceTestClient(app) as test_client:
            test_client.database_path = database_path
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        asyncio.run(engine.dispose())

def test_source_crud(client: TestClient) -> None:
    assert client.get("/api/sources/").json() == []

    response = client.post(
        "/api/sources/",
        json={"type": "rss", "name": "Example feed", "url": "https://example.com/rss"},
    )
    assert response.status_code == 201
    source = response.json()
    source_id = source["id"]
    assert source["enabled"] is True
    assert source["type"] == "rss"
    assert source["created_at"]

    response = client.get(f"/api/sources/{source_id}")
    assert response.status_code == 200
    assert response.json()["url"] == "https://example.com/rss"

    response = client.put(
        f"/api/sources/{source_id}",
        json={
            "type": "tg",
            "name": "Example channel",
            "url": "@example_channel",
            "enabled": False,
        },
    )
    assert response.status_code == 200
    assert response.json()["type"] == "tg"
    assert response.json()["enabled"] is False

    response = client.patch(f"/api/sources/{source_id}", json={"name": "Updated channel"})
    assert response.status_code == 200
    assert response.json()["name"] == "Updated channel"
    assert response.json()["url"] == "@example_channel"
    assert response.json()["enabled"] is False

    response = client.delete(f"/api/sources/{source_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/api/sources/").json() == []


def test_duplicate_url_returns_conflict(client: TestClient) -> None:
    source = {"type": "rss", "name": "First", "url": "https://example.com/rss"}
    assert client.post("/api/sources/", json=source).status_code == 201

    response = client.post(
        "/api/sources/",
        json={"type": "tg", "name": "Duplicate", "url": source["url"]},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "A source with this URL already exists"


@pytest.mark.parametrize(
    "payload",
    [
        {"type": "web", "name": "Example", "url": "https://example.com"},
        {"type": "rss", "name": "   ", "url": "https://example.com"},
        {"type": "rss", "name": "Example", "url": "   "},
        {"type": "rss", "name": "x" * 101, "url": "https://example.com"},
        {"type": "rss", "name": "Example", "url": "x" * 1001},
    ],
)
def test_invalid_source_data_returns_unprocessable_entity(
    client: TestClient, payload: dict[str, str]
) -> None:
    assert client.post("/api/sources/", json=payload).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"type": None},
        {"name": None},
        {"url": None},
        {"enabled": None},
    ],
)
def test_invalid_patch_returns_unprocessable_entity(
    client: TestClient, payload: dict[str, object]
) -> None:
    source = client.post(
        "/api/sources/",
        json={"type": "rss", "name": "Example", "url": "https://example.com/rss"},
    ).json()

    response = client.patch(f"/api/sources/{source['id']}", json=payload)

    assert response.status_code == 422


def test_patch_schema_documents_optional_non_nullable_fields(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    patch_schema = response.json()["components"]["schemas"]["SourcePatch"]
    assert patch_schema["minProperties"] == 1
    assert not patch_schema.get("required")
    for field_schema in patch_schema["properties"].values():
        assert field_schema.get("type") != "null"
        assert not any(
            option.get("type") == "null" for option in field_schema.get("anyOf", [])
        )


def test_patch_accepts_false_for_enabled(client: TestClient) -> None:
    source = client.post(
        "/api/sources/",
        json={"type": "rss", "name": "Example", "url": "https://example.com/rss"},
    ).json()

    response = client.patch(
        f"/api/sources/{source['id']}",
        json={"enabled": False},
    )

    assert response.status_code == 200
    assert response.json()["enabled"] is False


@pytest.mark.parametrize("method", ["get", "put", "patch", "delete"])
def test_missing_source_returns_not_found(client: TestClient, method: str) -> None:
    if method == "put":
        response = client.put(
            "/api/sources/999",
            json={
                "type": "rss",
                "name": "Missing",
                "url": "https://example.com/rss",
                "enabled": True,
            },
        )
    elif method == "patch":
        response = client.patch("/api/sources/999", json={"name": "Missing"})
    else:
        response = getattr(client, method)("/api/sources/999")

    assert response.status_code == 404


def test_deleting_source_preserves_news_and_clears_its_source_id(
    client: SourceTestClient,
) -> None:
    source = client.post(
        "/api/sources/",
        json={"type": "rss", "name": "Example", "url": "https://example.com/rss"},
    ).json()
    with sqlite3.connect(client.database_path) as connection:
        # noinspection SqlNoDataSourceInspection
        connection.execute(
            """
            INSERT INTO news_items (id, title, published_at, content_hash, source_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "14df8b60-6b69-4cdd-8ec6-d256b2f7b813",
                "Example news",
                "2026-01-01T00:00:00+00:00",
                "a" * 64,
                source["id"],
            ),
        )

    response = client.delete(f"/api/sources/{source['id']}")
    assert response.status_code == 204

    with sqlite3.connect(client.database_path) as connection:
        # noinspection SqlNoDataSourceInspection
        row = connection.execute(
            "SELECT source_id FROM news_items WHERE title = ?", ("Example news",)
        ).fetchone()

    assert row == (None,)
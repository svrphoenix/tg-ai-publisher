import asyncio
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.db import get_session
from app.main import app
from app.models import Base


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    database_path = tmp_path / "keywords.sqlite"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}", poolclass=NullPool
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    tables_created = False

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
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        asyncio.run(engine.dispose())


def test_keyword_crud(client: TestClient) -> None:
    assert client.get("/api/keywords/").json() == []

    response = client.post("/api/keywords/", json={"word": "  Python  "})
    assert response.status_code == 201
    keyword = response.json()
    assert keyword["word"] == "Python"

    keyword_id = keyword["id"]
    response = client.patch(f"/api/keywords/{keyword_id}", json={"word": "  uv  "})
    assert response.status_code == 200
    assert response.json()["word"] == "uv"
    assert client.get("/api/keywords/").json() == [{"id": keyword_id, "word": "uv"}]

    response = client.delete(f"/api/keywords/{keyword_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/api/keywords/").json() == []


@pytest.mark.parametrize("duplicate", ["python", "PYTHON", "Straße", "STRASSE"])
def test_duplicate_word_casefold_returns_conflict(
    client: TestClient, duplicate: str
) -> None:
    original = "Straße" if duplicate in {"Straße", "STRASSE"} else "Python"
    assert client.post("/api/keywords/", json={"word": original}).status_code == 201

    response = client.post("/api/keywords/", json={"word": duplicate})
    assert response.status_code == 409
    assert response.json()["detail"] == "A keyword with this word already exists"


def test_keyword_update_duplicate_returns_conflict(client: TestClient) -> None:
    first = client.post("/api/keywords/", json={"word": "python"}).json()
    second = client.post("/api/keywords/", json={"word": "fastapi"}).json()

    response = client.patch(
        f"/api/keywords/{second['id']}", json={"word": first["word"].upper()}
    )

    assert response.status_code == 409
    keywords = client.get("/api/keywords/").json()
    assert (
        next(item["word"] for item in keywords if item["id"] == second["id"])
        == "fastapi"
    )


@pytest.mark.parametrize("payload", [{}, {"word": None}, {"word": "   "}])
def test_invalid_keyword_patch_returns_unprocessable_entity(
    client: TestClient, payload: dict[str, object]
) -> None:
    keyword = client.post("/api/keywords/", json={"word": "python"}).json()

    response = client.patch(f"/api/keywords/{keyword['id']}", json=payload)

    assert response.status_code == 422


def test_too_long_keyword_returns_unprocessable_entity(client: TestClient) -> None:
    response = client.post("/api/keywords/", json={"word": "x" * 101})

    assert response.status_code == 422


def test_casefold_expansion_fits_normalized_column(client: TestClient) -> None:
    response = client.post("/api/keywords/", json={"word": "ß" * 100})

    assert response.status_code == 201


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_missing_keyword_returns_not_found(client: TestClient, method: str) -> None:
    kwargs = {"json": {"word": "python"}} if method == "patch" else {}
    response = getattr(client, method)("/api/keywords/999", **kwargs)

    assert response.status_code == 404


def test_individual_get_and_put_are_not_available(client: TestClient) -> None:
    keyword = client.post("/api/keywords/", json={"word": "python"}).json()
    keyword_url = f"/api/keywords/{keyword['id']}"

    assert client.get(keyword_url).status_code == 405
    assert client.put(keyword_url, json={"word": "fastapi"}).status_code == 405


def test_keyword_patch_openapi_documents_non_nullable_optional_field(
    client: TestClient,
) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    openapi = response.json()
    patch_schema = openapi["components"]["schemas"]["KeywordPatch"]
    assert patch_schema["minProperties"] == 1
    assert not patch_schema.get("required")
    word_schema = patch_schema["properties"]["word"]
    assert word_schema.get("type") != "null"
    assert not any(
        option.get("type") == "null" for option in word_schema.get("anyOf", [])
    )
    keyword_operations = openapi["paths"]["/api/keywords/{keyword_id}"]
    assert set(keyword_operations) == {"patch", "delete"}
    assert "get" in openapi["paths"]["/api/keywords/"]
import importlib.util
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Base, Keyword, NewsItem, Post, PostStatus, Source, SourceType


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def _make_news(
    *,
    title: str = "Story",
    content_hash: str = "a" * 64,
    url: str | None = None,
    source: Source | None = None,
) -> NewsItem:
    return NewsItem(
        title=title,
        url=url,
        summary="Summary",
        language="uk",
        published_at=datetime.now(timezone.utc),
        content_hash=content_hash,
        source=source,
    )


def test_persists_relations_and_defaults(db: Session) -> None:
    source = Source(type=SourceType.rss, name="Feed", url="https://example.com/rss")
    news = _make_news(content_hash="1" * 64, source=source)
    post = Post(news=news)
    db.add_all([source, news, post])
    db.commit()

    stored_news = db.scalar(select(NewsItem))
    stored_post = db.scalar(select(Post))

    assert stored_news is not None and isinstance(stored_news.id, UUID)
    assert stored_news.source is source
    assert stored_post is not None and stored_post.status is PostStatus.new
    assert stored_post.generated_text is None


def test_delete_behaviors(db: Session) -> None:
    source = Source(type=SourceType.tg, name="Channel", url="@channel")
    news = _make_news(content_hash="2" * 64, source=source)
    post = Post(news=news)
    db.add_all([source, news, post])
    db.commit()

    db.delete(source)
    db.commit()
    db.refresh(news)
    assert news.source_id is None

    db.delete(news)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


@pytest.mark.parametrize(
    ("first_obj", "duplicate_obj"),
    [
        (
            Source(type=SourceType.rss, name="Feed", url="https://example.com/rss"),
            Source(type=SourceType.tg, name="Dup", url="https://example.com/rss"),
        ),
        (
            Keyword(word="python"),
            Keyword(word="python"),
        ),
        (
            _make_news(url="https://example.com/1", content_hash="3" * 64),
            _make_news(url="https://example.com/1", content_hash="4" * 64),
        ),
        (
            _make_news(url="https://example.com/2", content_hash="5" * 64),
            _make_news(url="https://example.com/3", content_hash="5" * 64),
        ),
    ],
)
def test_unique_constraints(db: Session, first_obj: object, duplicate_obj: object) -> None:
    db.add(first_obj)
    db.commit()

    db.add(duplicate_obj)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def _load_migration(name: str):
    migration_path = Path(__file__).parents[1] / "alembic" / "versions" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{name}_migration", migration_path)
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


def test_migrations_roundtrip() -> None:
    migrations = [
        _load_migration("0001_initial_models"),
        _load_migration("0002_keyword_casefold"),
    ]

    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            for migration in migrations:
                migration.upgrade()
            assert set(inspect(conn).get_table_names()) == {
                "sources",
                "keywords",
                "news_items",
                "posts",
            }
            assert compare_metadata(ctx, Base.metadata) == []

            for migration in reversed(migrations):
                migration.downgrade()
            assert inspect(conn).get_table_names() == []
    engine.dispose()


def test_keyword_migration_rejects_casefold_collisions() -> None:
    initial_migration = _load_migration("0001_initial_models")
    keyword_migration = _load_migration("0002_keyword_casefold")

    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            initial_migration.upgrade()
            conn.execute(
                text("INSERT INTO keywords (word) VALUES ('Python'), ('python')")
            )
            with pytest.raises(RuntimeError, match="collide after Unicode casefold"):
                keyword_migration.upgrade()
            assert conn.execute(
                text("SELECT count(*) FROM keywords")
            ).scalar_one() == 2
    engine.dispose()

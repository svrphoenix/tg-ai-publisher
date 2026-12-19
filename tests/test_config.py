from alembic.config import Config
from pydantic import ValidationError
import pytest
from sqlalchemy.engine import make_url

from app.config import Settings


def test_builds_database_url_with_special_characters() -> None:
    settings = Settings(
        _env_file=None,
        database_url="",
        postgres_user="news user",
        postgres_password="p@ss:/% #",
        postgres_db="news db",
    )

    url = make_url(settings.database_url)

    assert url.drivername == "postgresql+asyncpg"
    assert url.username == "news user"
    assert url.password == "p@ss:/% #"
    assert url.database == "news db"
    assert url.host == "localhost"


def test_keeps_explicit_database_url() -> None:
    database_url = "postgresql+asyncpg://user:p%40ss%3A%2F%25@localhost:5432/publisherdb"

    settings = Settings(_env_file=None, database_url=database_url)

    assert settings.database_url == database_url


def test_alembic_config_accepts_percent_encoded_database_url() -> None:
    database_url = "postgresql+asyncpg://user:p%40ss%3A%2F%25@localhost:5432/publisherdb"
    config = Config()

    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

    assert config.get_main_option("sqlalchemy.url") == database_url


def test_requires_database_url_or_all_postgres_settings() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="")
from enum import StrEnum
from typing import TYPE_CHECKING

from app.models.base import TimestampMixin, Base
from sqlalchemy import UniqueConstraint, Integer, Enum, String, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.post import NewsItem

class SourceType(StrEnum):
    rss = "rss"
    tg = "tg"

class Source(TimestampMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("url", name="uq_sources_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[SourceType] = mapped_column(
        Enum(
            SourceType,
            native_enum=False,
            create_constraint=True,
            name="source_type",
        ),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    enabled: Mapped[bool] = mapped_column(
        default=True, server_default=true(), nullable=False
    )

    news: Mapped[list["NewsItem"]] = relationship(
        back_populates="source", passive_deletes=True
    )

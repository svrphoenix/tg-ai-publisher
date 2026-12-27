from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Integer, ForeignKey, Text, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampMixin, Base

if TYPE_CHECKING:
    from app.models.news import NewsItem


class PostStatus(StrEnum):
    new = "new"
    generated = "generated"
    published = "published"
    failed = "failed"

class Post(TimestampMixin, Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    news_id: Mapped[UUID] = mapped_column(
        ForeignKey("news_items.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    generated_text: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[PostStatus] = mapped_column(
        Enum(
            PostStatus,
            native_enum=False,
            create_constraint=True,
            name="post_status",
        ),
        default=PostStatus.new,
        server_default=PostStatus.new.value,
        nullable=False,
    )
    news: Mapped["NewsItem"] = relationship(back_populates="posts")

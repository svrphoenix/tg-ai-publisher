from app.models.base import Base
from sqlalchemy import UniqueConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column


class Keyword(Base):
    __tablename__ = "keywords"
    __table_args__ = (UniqueConstraint("word", name="uq_keywords_word"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    word: Mapped[str] = mapped_column(String(100), nullable=False)

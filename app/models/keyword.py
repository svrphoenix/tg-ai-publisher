from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.models.base import Base


class Keyword(Base):
    __tablename__ = "keywords"
    __table_args__ = (
        UniqueConstraint("word", name="uq_keywords_word"),
        UniqueConstraint("normalized_word", name="uq_keywords_normalized_word"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    word: Mapped[str] = mapped_column(String(100), nullable=False)
    normalized_word: Mapped[str] = mapped_column(String(300), nullable=False)

    @validates("word")
    def normalize_word(self, _key: str, word: str) -> str:
        self.normalized_word = word.casefold()
        return word

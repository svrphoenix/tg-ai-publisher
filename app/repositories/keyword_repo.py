from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.models.keyword import Keyword


def _is_duplicate_word(error: IntegrityError) -> bool:
    original: BaseException | None = error.orig
    seen: set[int] = set()

    while original is not None and id(original) not in seen:
        seen.add(id(original))
        constraint_name = getattr(original, "constraint_name", None)
        if constraint_name == "uq_keywords_normalized_word":
            return True
        if str(original).lower() == (
            "unique constraint failed: keywords.normalized_word"
        ):
            return True
        original = original.__cause__

    return False


class KeywordRepository:
    """Repository for managing keywords."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            if _is_duplicate_word(error):
                raise ConflictError("A keyword with this word already exists") from error
            raise

    async def refresh(self, keyword: Keyword) -> Keyword:
        await self.session.refresh(keyword)
        return keyword

    async def list_all(self) -> Sequence[Keyword]:
        result = await self.session.scalars(select(Keyword).order_by(Keyword.id))
        return result.all()

    async def get_by_id(self, keyword_id: int) -> Keyword | None:
        return await self.session.get(Keyword, keyword_id)

    def add(self, keyword: Keyword) -> None:
        self.session.add(keyword)

    async def delete_by_id(self, keyword_id: int) -> bool:
        result = await self.session.execute(
            delete(Keyword)
            .where(Keyword.id == keyword_id)
            .returning(Keyword.id)
        )
        await self.commit()
        return result.scalar_one_or_none() is not None
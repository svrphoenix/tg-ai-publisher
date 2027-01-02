from collections.abc import Sequence

from app.core.exceptions import NotFoundError
from app.models.keyword import Keyword
from app.repositories.keyword_repo import KeywordRepository
from app.schemas.keyword import KeywordCreate, KeywordPatch


class KeywordService:
    """Service for managing keywords."""

    def __init__(self, repo: KeywordRepository) -> None:
        self.repo = repo

    async def list_keywords(self) -> Sequence[Keyword]:
        return await self.repo.list_all()

    async def get_keyword(self, keyword_id: int) -> Keyword:
        keyword = await self.repo.get_by_id(keyword_id)
        if keyword is None:
            raise NotFoundError("Keyword not found")
        return keyword

    async def create_keyword(self, payload: KeywordCreate) -> Keyword:
        keyword = Keyword(word=payload.word)
        self.repo.add(keyword)
        await self.repo.commit()
        return await self.repo.refresh(keyword)

    async def update_keyword(self, keyword_id: int, payload: KeywordPatch) -> Keyword:
        keyword = await self.get_keyword(keyword_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(keyword, field, value)
        await self.repo.commit()
        return await self.repo.refresh(keyword)

    async def delete_keyword(self, keyword_id: int) -> None:
        deleted = await self.repo.delete_by_id(keyword_id)
        if not deleted:
            raise NotFoundError("Keyword not found")
from collections.abc import Sequence

from app.core.exceptions import NotFoundError
from app.models.source import Source
from app.repositories.source_repo import SourceRepository
from app.schemas.source import SourceCreate, SourcePatch, SourceUpdate


class SourceService:
    """Service for managing sources."""
    def __init__(self, repo: SourceRepository) -> None:
        self.repo = repo

    async def list_sources(self) -> Sequence[Source]:
        return await self.repo.list_all()

    async def get_source(self, source_id: int) -> Source:
        source = await self.repo.get_by_id(source_id)
        if source is None:
            raise NotFoundError("Source not found")
        return source

    async def create_source(self, payload: SourceCreate) -> Source:
        source = Source(**payload.model_dump())
        self.repo.add(source)
        await self.repo.commit()
        return await self.repo.refresh(source)

    async def replace_source(self, source_id: int, payload: SourceUpdate) -> Source:
        source = await self.get_source(source_id)
        for field, value in payload.model_dump().items():
            setattr(source, field, value)
        await self.repo.commit()
        return await self.repo.refresh(source)

    async def update_source(self, source_id: int, payload: SourcePatch) -> Source:
        source = await self.get_source(source_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(source, field, value)
        await self.repo.commit()
        return await self.repo.refresh(source)

    async def delete_source(self, source_id: int) -> None:
        deleted = await self.repo.delete_by_id(source_id)
        if not deleted:
            raise NotFoundError("Source not found")
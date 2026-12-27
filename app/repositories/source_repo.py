from collections.abc import Sequence

from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.models.source import Source


def _is_duplicate_url(error: IntegrityError) -> bool:
    original = error.orig
    if original is None:
        return False
    constraint_name = getattr(original, "constraint_name", None)
    if constraint_name == "uq_sources_url":
        return True
    msg = str(original).lower()
    if "uq_sources_url" in msg or "unique constraint failed: sources.url" in msg:
        return True
    if getattr(original, "sqlstate", None) == "23505":
        return constraint_name == "uq_sources_url"

    return False

class SourceRepository:
    """Repository for managing sources."""
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            if _is_duplicate_url(error):
                raise ConflictError("A source with this URL already exists") from error
            raise

    async def refresh(self, source: Source) -> Source:
        await self.session.refresh(source)
        return source

    async def list_all(self) -> Sequence[Source]:
        result = await self.session.scalars(select(Source).order_by(Source.id))
        return result.all()

    async def get_by_id(self, source_id: int) -> Source | None:
        return await self.session.get(Source, source_id)

    def add(self, source: Source) -> None:
        self.session.add(source)

    async def delete_by_id(self, source_id: int) -> bool:
        result = await self.session.execute(
            delete(Source)
            .where(Source.id == source_id)
            .returning(Source.id)
        )
        await self.commit()
        return result.scalar_one_or_none() is not None
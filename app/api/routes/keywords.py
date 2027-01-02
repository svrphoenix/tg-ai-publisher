from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.db import SessionDep
from app.models.keyword import Keyword
from app.repositories.keyword_repo import KeywordRepository
from app.schemas.keyword import KeywordCreate, KeywordPatch, KeywordRead
from app.services.keyword_service import KeywordService

router = APIRouter(prefix="/api/keywords", tags=["keywords"])


def get_keyword_service(session: SessionDep) -> KeywordService:
    return KeywordService(KeywordRepository(session))


KeywordServiceDep = Annotated[KeywordService, Depends(get_keyword_service)]


@router.get("/", response_model=list[KeywordRead])
async def list_keywords(service: KeywordServiceDep) -> Sequence[Keyword]:
    return await service.list_keywords()


@router.post("/", response_model=KeywordRead, status_code=status.HTTP_201_CREATED)
async def create_keyword(payload: KeywordCreate, service: KeywordServiceDep) -> Keyword:
    return await service.create_keyword(payload)


@router.patch("/{keyword_id}", response_model=KeywordRead)
async def update_keyword(
    keyword_id: int, payload: KeywordPatch, service: KeywordServiceDep
) -> Keyword:
    return await service.update_keyword(keyword_id, payload)


@router.delete("/{keyword_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_keyword(keyword_id: int, service: KeywordServiceDep) -> Response:
    await service.delete_keyword(keyword_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
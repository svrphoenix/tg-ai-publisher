from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.db import SessionDep
from app.models.source import Source
from app.repositories.source_repo import SourceRepository
from app.schemas.source import SourceCreate, SourcePatch, SourceRead, SourceUpdate
from app.services.source_service import SourceService

router = APIRouter(prefix="/api/sources", tags=["sources"])


def get_source_service(session: SessionDep) -> SourceService:
    return SourceService(SourceRepository(session))


SourceServiceDep = Annotated[SourceService, Depends(get_source_service)]


@router.get("/", response_model=list[SourceRead])
async def list_sources(service: SourceServiceDep) -> Sequence[Source]:
    return await service.list_sources()


@router.post("/", response_model=SourceRead, status_code=status.HTTP_201_CREATED)
async def create_source(payload: SourceCreate, service: SourceServiceDep) -> Source:
    return await service.create_source(payload)


@router.get("/{source_id}", response_model=SourceRead)
async def get_source(source_id: int, service: SourceServiceDep) -> Source:
    return await service.get_source(source_id)


@router.put("/{source_id}", response_model=SourceRead)
async def replace_source(source_id: int, payload: SourceUpdate, service: SourceServiceDep) -> Source:
    return await service.replace_source(source_id, payload)


@router.patch("/{source_id}", response_model=SourceRead)
async def update_source(source_id: int, payload: SourcePatch, service: SourceServiceDep) -> Source:
    return await service.update_source(source_id, payload)


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(source_id: int, service: SourceServiceDep) -> Response:
    await service.delete_source(source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
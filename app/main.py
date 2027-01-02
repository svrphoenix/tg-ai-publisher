from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routes.keywords import router as keywords_router
from app.api.routes.sources import router as sources_router
from app.core.exceptions import ConflictError, NotFoundError

app = FastAPI(title="TG AI Publisher")

@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )

@app.exception_handler(ConflictError)
async def conflict_handler(_request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )

app.include_router(sources_router)
app.include_router(keywords_router)

@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
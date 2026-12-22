from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.routes.documents import router as documents_router
from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.projects import router as projects_router
from app.core.config import get_settings
from app.services.errors import (
    InvalidUploadError,
    ResourceConflictError,
    ResourceNotFoundError,
    UploadTooLargeError,
)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Plataforma local de inteligência documental para engenharia.",
)
app.include_router(health_router)
app.include_router(projects_router)
app.include_router(documents_router)


@app.exception_handler(ResourceNotFoundError)
async def resource_not_found_handler(
    request: Request, exc: ResourceNotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ResourceConflictError)
async def resource_conflict_handler(
    request: Request, exc: ResourceConflictError
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(InvalidUploadError)
async def invalid_upload_handler(request: Request, exc: InvalidUploadError) -> JSONResponse:
    return JSONResponse(status_code=415, content={"detail": str(exc)})


@app.exception_handler(UploadTooLargeError)
async def upload_too_large_handler(
    request: Request, exc: UploadTooLargeError
) -> JSONResponse:
    return JSONResponse(status_code=413, content={"detail": str(exc)})

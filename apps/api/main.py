from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.agents import router as agents_router
from apps.api.memories import router as memories_router
from apps.api.partitions import router as partitions_router
from core.aim.exceptions import (
    AIMError,
    NotFoundError,
)
from core.aim.projects.models import (
    ProjectCreate,
    ProjectService,
    ProjectUpdate,
)
from core.aim.storage import close_storage, initialize_storage
from core.aim.storage.config import get_settings
from core.aim.storage.registry import RegistryDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

registry_db: RegistryDatabase | None = None
project_service: ProjectService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global registry_db, project_service

    await initialize_storage()
    registry_db = RegistryDatabase()
    await registry_db.initialize()
    project_service = ProjectService(registry_db)

    logger.info("AIM API started")
    yield

    await close_storage()
    logger.info("AIM API stopped")


app = FastAPI(
    title="AIM API",
    description="AI Intelligent Memory - REST API",
    version="0.1.0-dev",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents_router)
app.include_router(partitions_router)
app.include_router(memories_router)


@app.exception_handler(AIMError)
async def aim_error_handler(request: Request, exc: AIMError):
    status_code = {
        "NOT_FOUND": 404,
        "CONFLICT": 409,
        "VALIDATION_ERROR": 422,
        "FORBIDDEN": 403,
        "UNAUTHORIZED": 401,
        "VERSION_CONFLICT": 409,
        "RATE_LIMITED": 429,
        "CONFIGURATION_ERROR": 500,
        "INTERNAL_ERROR": 500,
    }.get(exc.code, 500)

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
            "meta": {"request_id": request.headers.get("x-request-id", "unknown")},
        },
    )


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "0.1.0-dev",
        "database": "connected",
    }


@app.get("/api/v1/projects", response_model_exclude_none=True)
async def list_projects(status: str | None = None, limit: int = 50, offset: int = 0):
    return await project_service.list(status, limit, offset)


@app.post("/api/v1/projects", status_code=201)
async def create_project(project: ProjectCreate):
    return await project_service.create(project)


@app.get("/api/v1/projects/{project_id}")
async def get_project(project_id: str):
    project = await project_service.get(project_id)
    if not project:
        raise NotFoundError("Project", project_id)
    return project


@app.patch("/api/v1/projects/{project_id}")
async def update_project(project_id: str, update: ProjectUpdate):
    project = await project_service.update(project_id, update)
    if not project:
        raise NotFoundError("Project", project_id)
    return project


@app.post("/api/v1/projects/{project_id}/archive")
async def archive_project(project_id: str):
    success = await project_service.archive(project_id)
    if not success:
        raise NotFoundError("Project", project_id)
    return {"message": "Project archived"}


@app.delete("/api/v1/projects/{project_id}")
async def delete_project(project_id: str):
    success = await project_service.delete(project_id)
    if not success:
        raise NotFoundError("Project", project_id)
    return {"message": "Project deleted"}


def run():
    import uvicorn

    uvicorn.run(
        "apps.api.main:app",
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.reload,
        workers=settings.server.workers,
    )


if __name__ == "__main__":
    run()

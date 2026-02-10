from fastapi import APIRouter

from app.api.endpoints import documents, search, upload

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(upload.router, prefix="/documents", tags=["documents"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(search.router, prefix="/search", tags=["search"])

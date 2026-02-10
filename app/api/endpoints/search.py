from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_claude_service, get_embedding_service, get_search_service
from app.db.session import get_db
from app.schemas.search import (
    SearchByExcerptRequest,
    SearchByIdeaRequest,
    SearchResponse,
)
from app.services.claude_service import ClaudeService
from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchService

router = APIRouter()


@router.post("/excerpt", response_model=SearchResponse)
async def search_by_excerpt(
    request: SearchByExcerptRequest,
    db: AsyncSession = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    search_service: SearchService = Depends(get_search_service),
):
    query_embedding = await embedding_service.generate_single_embedding(
        request.excerpt
    )
    results = await search_service.search_by_embedding(
        query_embedding, request.top_k, request.similarity_threshold, db
    )
    return SearchResponse(
        query=request.excerpt,
        search_type="excerpt",
        results=results,
        total_results=len(results),
    )


@router.post("/idea", response_model=SearchResponse)
async def search_by_idea(
    request: SearchByIdeaRequest,
    db: AsyncSession = Depends(get_db),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    claude_service: ClaudeService = Depends(get_claude_service),
    search_service: SearchService = Depends(get_search_service),
):
    expanded_query = await claude_service.expand_idea(request.idea)
    query_embedding = await embedding_service.generate_single_embedding(
        expanded_query
    )
    results = await search_service.search_by_embedding(
        query_embedding, request.top_k, request.similarity_threshold, db
    )
    return SearchResponse(
        query=request.idea,
        search_type="idea",
        results=results,
        total_results=len(results),
        expanded_query=expanded_query,
    )

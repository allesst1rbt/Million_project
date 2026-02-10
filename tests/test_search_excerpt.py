import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.search import ChunkMatch, SearchResult


@pytest.mark.asyncio
async def test_search_excerpt_returns_results(client):
    mock_results = [
        SearchResult(
            document_id=uuid.uuid4(),
            filename="test.pdf",
            file_type="pdf",
            best_similarity_score=0.95,
            matching_chunks=[
                ChunkMatch(
                    chunk_id=uuid.uuid4(),
                    chunk_index=0,
                    content="Sample matching content",
                    similarity_score=0.95,
                    page_number=1,
                )
            ],
        )
    ]

    mock_db = AsyncMock()

    async def mock_get_db():
        yield mock_db

    with (
        patch("app.api.endpoints.search.get_db", mock_get_db),
        patch("app.api.endpoints.search.get_embedding_service") as mock_emb,
        patch("app.api.endpoints.search.get_search_service") as mock_search,
    ):
        emb_service = AsyncMock()
        emb_service.generate_single_embedding = AsyncMock(
            return_value=[0.1] * 1536
        )
        mock_emb.return_value = emb_service

        search_service = AsyncMock()
        search_service.search_by_embedding = AsyncMock(return_value=mock_results)
        mock_search.return_value = search_service

        response = await client.post(
            "/api/v1/search/excerpt",
            json={"excerpt": "This is a sample text to search for in the database"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["search_type"] == "excerpt"
        assert data["total_results"] == 1
        assert data["results"][0]["best_similarity_score"] == 0.95


@pytest.mark.asyncio
async def test_search_excerpt_validates_min_length(client):
    mock_db = AsyncMock()

    async def mock_get_db():
        yield mock_db

    with patch("app.api.endpoints.search.get_db", mock_get_db):
        response = await client.post(
            "/api/v1/search/excerpt",
            json={"excerpt": "short"},
        )
        assert response.status_code == 422

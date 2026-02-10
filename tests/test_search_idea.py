import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.search import ChunkMatch, SearchResult


@pytest.mark.asyncio
async def test_search_idea_expands_query(client):
    mock_results = [
        SearchResult(
            document_id=uuid.uuid4(),
            filename="report.pdf",
            file_type="pdf",
            best_similarity_score=0.88,
            matching_chunks=[
                ChunkMatch(
                    chunk_id=uuid.uuid4(),
                    chunk_index=2,
                    content="Related content about machine learning",
                    similarity_score=0.88,
                    page_number=3,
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
        patch("app.api.endpoints.search.get_claude_service") as mock_claude,
        patch("app.api.endpoints.search.get_search_service") as mock_search,
    ):
        emb_service = AsyncMock()
        emb_service.generate_single_embedding = AsyncMock(
            return_value=[0.1] * 1536
        )
        mock_emb.return_value = emb_service

        claude_service = AsyncMock()
        claude_service.expand_idea = AsyncMock(
            return_value="Expanded: Machine learning in healthcare covers "
            "neural networks, patient diagnosis, medical imaging..."
        )
        mock_claude.return_value = claude_service

        search_service = AsyncMock()
        search_service.search_by_embedding = AsyncMock(return_value=mock_results)
        mock_search.return_value = search_service

        response = await client.post(
            "/api/v1/search/idea",
            json={"idea": "machine learning in healthcare"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["search_type"] == "idea"
        assert data["expanded_query"] is not None
        assert "Expanded" in data["expanded_query"]
        assert data["total_results"] == 1


@pytest.mark.asyncio
async def test_search_idea_validates_min_length(client):
    mock_db = AsyncMock()

    async def mock_get_db():
        yield mock_db

    with patch("app.api.endpoints.search.get_db", mock_get_db):
        response = await client.post(
            "/api/v1/search/idea",
            json={"idea": "ab"},
        )
        assert response.status_code == 422

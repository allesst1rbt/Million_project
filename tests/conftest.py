from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def mock_db():
    session = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.delete = AsyncMock()
    session.add = MagicMock()
    session.add_all = MagicMock()
    session.execute = AsyncMock()
    session.rollback = AsyncMock()
    return session


@pytest.fixture
def mock_embedding_service():
    service = AsyncMock()
    service.generate_embeddings = AsyncMock(return_value=[[0.1] * 1536])
    service.generate_single_embedding = AsyncMock(return_value=[0.1] * 1536)
    return service


@pytest.fixture
def mock_claude_service():
    service = AsyncMock()
    service.expand_idea = AsyncMock(
        return_value="Expanded description of the idea with related concepts."
    )
    return service


@pytest.fixture
def mock_search_service():
    service = AsyncMock()
    service.search_by_embedding = AsyncMock(return_value=[])
    return service


@pytest.fixture
def mock_document_processor():
    processor = AsyncMock()
    processor.process_document = AsyncMock()
    return processor


@pytest.fixture
async def client():
    with patch("app.main.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_conn.execute = AsyncMock()
        mock_ctx = AsyncMock()
        mock_ctx.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_ctx.__aexit__ = AsyncMock()
        mock_engine.begin = MagicMock(return_value=mock_ctx)
        mock_engine.dispose = AsyncMock()

        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as ac:
            yield ac

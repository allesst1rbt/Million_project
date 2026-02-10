from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.api.endpoints.upload import ALLOWED_MIME_TYPES


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_file_type(client):
    with patch("app.api.endpoints.upload.get_db") as mock_get_db:
        mock_get_db.return_value = AsyncMock()

        response = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.txt", b"hello world", "text/plain")},
        )
        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]


def test_allowed_mime_types():
    assert "application/pdf" in ALLOWED_MIME_TYPES
    assert "image/jpeg" in ALLOWED_MIME_TYPES
    assert "image/png" in ALLOWED_MIME_TYPES
    assert "image/gif" in ALLOWED_MIME_TYPES
    assert "image/webp" in ALLOWED_MIME_TYPES
    assert "text/plain" not in ALLOWED_MIME_TYPES


@pytest.mark.asyncio
async def test_upload_accepts_pdf(client):
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    async def mock_get_db():
        yield mock_db

    with (
        patch("app.api.endpoints.upload.get_db", mock_get_db),
        patch("app.api.endpoints.upload.get_document_processor") as mock_proc,
    ):
        mock_proc.return_value = AsyncMock()

        response = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.pdf", b"%PDF-1.4 fake content", "application/pdf")},
        )
        assert response.status_code == 202
        data = response.json()
        assert data["status"] == "processing"
        assert data["message"] == "Document uploaded and processing started"

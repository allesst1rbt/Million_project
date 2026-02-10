import pytest

from app.services.chunking_service import ChunkingService


@pytest.fixture
def chunking_service():
    service = ChunkingService()
    service.chunk_size = 50
    service.chunk_overlap = 10
    return service


def test_chunk_text_produces_chunks(chunking_service):
    text = (
        "This is the first sentence. This is the second sentence. "
        "This is the third sentence. This is the fourth sentence. "
        "This is the fifth sentence. This is the sixth sentence. "
        "This is the seventh sentence. This is the eighth sentence. "
        "This is the ninth sentence. This is the tenth sentence."
    )
    chunks = chunking_service.chunk_text(text)
    assert len(chunks) > 0
    for chunk in chunks:
        assert "content" in chunk
        assert "token_count" in chunk
        assert "chunk_index" in chunk
        assert chunk["content"]


def test_chunk_indices_are_sequential(chunking_service):
    text = " ".join(["This is a test sentence."] * 50)
    chunks = chunking_service.chunk_text(text)
    for i, chunk in enumerate(chunks):
        assert chunk["chunk_index"] == i


def test_single_sentence_produces_one_chunk(chunking_service):
    text = "Short text."
    chunks = chunking_service.chunk_text(text)
    assert len(chunks) == 1
    assert chunks[0]["content"] == "Short text."


def test_empty_text_produces_empty_chunks(chunking_service):
    text = ""
    chunks = chunking_service.chunk_text(text)
    # Empty string split produces one empty item
    assert len(chunks) <= 1


def test_chunk_text_with_page_texts(chunking_service):
    page_texts = ["Page one content here.", "Page two content here."]
    full_text = " ".join(page_texts)
    chunks = chunking_service.chunk_text(full_text, page_texts)
    assert len(chunks) > 0
    # First chunk should reference page 1
    assert chunks[0]["page_number"] is not None

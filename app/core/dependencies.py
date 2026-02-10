from functools import lru_cache

from app.services.claude_service import ClaudeService
from app.services.document_processor import DocumentProcessor
from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchService


@lru_cache
def get_document_processor() -> DocumentProcessor:
    return DocumentProcessor()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache
def get_claude_service() -> ClaudeService:
    return ClaudeService()


@lru_cache
def get_search_service() -> SearchService:
    return SearchService()

import uuid

from pydantic import BaseModel, Field


class SearchByExcerptRequest(BaseModel):
    excerpt: str = Field(
        ..., min_length=10, max_length=5000,
        description="Text snippet to search for",
    )
    top_k: int = Field(default=5, ge=1, le=50)
    similarity_threshold: float = Field(default=0.0, ge=0.0, le=1.0)


class SearchByIdeaRequest(BaseModel):
    idea: str = Field(
        ..., min_length=5, max_length=2000,
        description="Concept or idea to search for",
    )
    top_k: int = Field(default=5, ge=1, le=50)
    similarity_threshold: float = Field(default=0.0, ge=0.0, le=1.0)


class ChunkMatch(BaseModel):
    chunk_id: uuid.UUID
    chunk_index: int
    content: str
    similarity_score: float
    page_number: int | None


class SearchResult(BaseModel):
    document_id: uuid.UUID
    filename: str
    file_type: str
    best_similarity_score: float
    matching_chunks: list[ChunkMatch]


class SearchResponse(BaseModel):
    query: str
    search_type: str
    results: list[SearchResult]
    total_results: int
    expanded_query: str | None = None

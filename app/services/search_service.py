import uuid
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import DocumentChunk
from app.models.document import Document, ProcessingStatus
from app.schemas.search import ChunkMatch, SearchResult


class SearchService:
    async def search_by_embedding(
        self,
        query_embedding: list[float],
        top_k: int,
        threshold: float,
        db: AsyncSession,
    ) -> list[SearchResult]:
        similarity = (
            1 - DocumentChunk.embedding.cosine_distance(query_embedding)
        ).label("similarity")

        stmt = (
            select(DocumentChunk, Document, similarity)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(Document.status == ProcessingStatus.COMPLETED)
            .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
            .limit(top_k * 5)
        )

        result = await db.execute(stmt)
        rows = result.all()

        # Group by document
        doc_chunks: dict[uuid.UUID, dict] = defaultdict(
            lambda: {"document": None, "chunks": []}
        )

        for chunk, document, sim_score in rows:
            if sim_score < threshold:
                continue

            doc_id = document.id
            doc_chunks[doc_id]["document"] = document
            doc_chunks[doc_id]["chunks"].append(
                ChunkMatch(
                    chunk_id=chunk.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content[:500],
                    similarity_score=round(float(sim_score), 4),
                    page_number=chunk.page_number,
                )
            )

        # Build results ranked by best chunk similarity
        results: list[SearchResult] = []
        for doc_data in doc_chunks.values():
            document = doc_data["document"]
            chunks = sorted(
                doc_data["chunks"],
                key=lambda c: c.similarity_score,
                reverse=True,
            )
            results.append(
                SearchResult(
                    document_id=document.id,
                    filename=document.original_filename,
                    file_type=document.file_type.value,
                    best_similarity_score=chunks[0].similarity_score,
                    matching_chunks=chunks[:3],
                )
            )

        results.sort(key=lambda r: r.best_similarity_score, reverse=True)
        return results[:top_k]

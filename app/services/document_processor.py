import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import DocumentChunk
from app.models.document import Document, DocumentType, ProcessingStatus
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.image_service import ImageService
from app.services.pdf_service import PdfService

logger = logging.getLogger(__name__)


class DocumentProcessor:
    def __init__(self):
        self.pdf_service = PdfService()
        self.image_service = ImageService()
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()

    async def process_document(
        self,
        document_id: uuid.UUID,
        file_bytes: bytes,
        file_type: str,
        mime_type: str,
        db: AsyncSession,
    ) -> None:
        stmt = select(Document).where(Document.id == document_id)
        result = await db.execute(stmt)
        document = result.scalar_one()
        document.status = ProcessingStatus.PROCESSING
        await db.commit()

        try:
            # Step 1: Extract text
            if file_type == DocumentType.PDF:
                full_text, page_texts, page_count = (
                    await self.pdf_service.extract_text(file_bytes)
                )
                document.page_count = page_count
            else:
                description = await self.image_service.analyze_image(
                    file_bytes, mime_type
                )
                full_text = description
                page_texts = None

            if not full_text or not full_text.strip():
                raise ValueError("No text could be extracted from the document")

            # Step 2: Chunk text
            chunks = self.chunking_service.chunk_text(full_text, page_texts)

            if not chunks:
                raise ValueError("Text chunking produced no chunks")

            # Step 3: Generate embeddings
            chunk_contents = [c["content"] for c in chunks]
            embeddings = await self.embedding_service.generate_embeddings(
                chunk_contents
            )

            # Step 4: Persist chunks
            db_chunks = []
            for chunk, embedding in zip(chunks, embeddings):
                db_chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=chunk["chunk_index"],
                    content=chunk["content"],
                    token_count=chunk["token_count"],
                    page_number=chunk["page_number"],
                    embedding=embedding,
                )
                db_chunks.append(db_chunk)

            db.add_all(db_chunks)

            # Step 5: Update document
            document.full_text = full_text
            document.chunk_count = len(db_chunks)
            document.status = ProcessingStatus.COMPLETED
            await db.commit()

            logger.info(
                "Document %s processed: %d chunks created",
                document_id,
                len(db_chunks),
            )

        except Exception as e:
            await db.rollback()
            # Re-fetch document after rollback
            stmt = select(Document).where(Document.id == document_id)
            result = await db.execute(stmt)
            document = result.scalar_one()
            document.status = ProcessingStatus.FAILED
            document.error_message = str(e)
            await db.commit()
            logger.exception("Failed to process document %s", document_id)

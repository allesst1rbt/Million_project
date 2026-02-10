import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import DocumentNotFoundError
from app.db.session import get_db
from app.models.document import Document, ProcessingStatus
from app.schemas.document import (
    ChunkSummary,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
)

router = APIRouter()


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Document).order_by(Document.created_at.desc())
    count_stmt = select(func.count(Document.id))

    if status:
        try:
            status_enum = ProcessingStatus(status)
            stmt = stmt.where(Document.status == status_enum)
            count_stmt = count_stmt.where(Document.status == status_enum)
        except ValueError:
            pass

    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    documents = result.scalars().all()

    return DocumentListResponse(
        documents=[
            DocumentResponse.model_validate(doc) for doc in documents
        ],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Document)
        .options(selectinload(Document.chunks))
        .where(Document.id == document_id)
    )
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()

    if not document:
        raise DocumentNotFoundError(str(document_id))

    chunks = [
        ChunkSummary(
            id=chunk.id,
            chunk_index=chunk.chunk_index,
            content=chunk.content[:200],
            token_count=chunk.token_count,
            page_number=chunk.page_number,
        )
        for chunk in sorted(document.chunks, key=lambda c: c.chunk_index)
    ]

    return DocumentDetailResponse(
        id=document.id,
        filename=document.filename,
        original_filename=document.original_filename,
        file_type=document.file_type.value,
        file_size_bytes=document.file_size_bytes,
        mime_type=document.mime_type,
        status=document.status.value,
        page_count=document.page_count,
        chunk_count=document.chunk_count,
        created_at=document.created_at,
        updated_at=document.updated_at,
        full_text=document.full_text,
        error_message=document.error_message,
        chunks=chunks,
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()

    if not document:
        raise DocumentNotFoundError(str(document_id))

    await db.delete(document)
    await db.commit()

    return {"message": "Document deleted successfully"}

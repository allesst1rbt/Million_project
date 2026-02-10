import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_document_processor
from app.core.exceptions import UnsupportedFileTypeError
from app.db.session import get_db
from app.models.document import Document, DocumentType, ProcessingStatus
from app.schemas.document import DocumentUploadResponse
from app.services.document_processor import DocumentProcessor

router = APIRouter()

ALLOWED_MIME_TYPES = {
    "application/pdf": DocumentType.PDF,
    "image/jpeg": DocumentType.IMAGE,
    "image/png": DocumentType.IMAGE,
    "image/gif": DocumentType.IMAGE,
    "image/webp": DocumentType.IMAGE,
}


@router.post("/upload", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    processor: DocumentProcessor = Depends(get_document_processor),
):
    mime_type = file.content_type or ""
    if mime_type not in ALLOWED_MIME_TYPES:
        raise UnsupportedFileTypeError(mime_type)

    file_bytes = await file.read()
    file_type = ALLOWED_MIME_TYPES[mime_type]
    stored_filename = f"{uuid.uuid4()}.{mime_type.split('/')[-1]}"

    document = Document(
        filename=stored_filename,
        original_filename=file.filename or "unknown",
        file_type=file_type,
        file_size_bytes=len(file_bytes),
        mime_type=mime_type,
        status=ProcessingStatus.PENDING,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    background_tasks.add_task(
        processor.process_document,
        document.id,
        file_bytes,
        file_type,
        mime_type,
        db,
    )

    return DocumentUploadResponse(
        id=document.id,
        filename=document.original_filename,
        status="processing",
        message="Document uploaded and processing started",
    )

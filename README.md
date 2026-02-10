# Milion RAG API

Document analysis system using Retrieval-Augmented Generation (RAG). Upload PDFs and images, extract and index their content, then search semantically by text excerpt or by abstract idea.

## Stack

- **API**: Python 3.12, FastAPI (async)
- **Database**: PostgreSQL 17 + pgvector (HNSW cosine index)
- **LLM**: Anthropic Claude Sonnet 4 (text analysis + vision)
- **Embeddings**: OpenAI text-embedding-3-small (1536 dimensions)
- **Infrastructure**: Docker Compose

## Architecture

```
Upload PDF/Image
       |
       v
 Extract text -----> pdfplumber (PDF text)
       |              pdf2image + Claude Vision (scanned pages)
       |              Claude Vision (standalone images)
       v
 Chunk text (tiktoken, 512 tokens, 50 overlap)
       |
       v
 Generate embeddings (OpenAI, batched)
       |
       v
 Store in PostgreSQL + pgvector
```

**Search by Excerpt** — embeds the query text directly and runs cosine similarity search against stored chunks.

**Search by Idea** — Claude expands the idea into a rich multi-paragraph description, embeds that expansion, then runs the same cosine search. This captures broader conceptual matches.

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
```

### 2. Start services

```bash
docker compose up --build
```

### 3. Run database migrations

```bash
docker exec milion_app alembic upgrade head
```

The API is now available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

## API Endpoints

### Health

```
GET /api/v1/health
```

### Upload Document

```
POST /api/v1/documents/upload
Content-Type: multipart/form-data
```

Accepts PDF, JPEG, PNG, GIF, and WEBP files. Returns `202` immediately — processing happens in the background.

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@document.pdf"
```

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "document.pdf",
  "status": "processing",
  "message": "Document uploaded and processing started"
}
```

### List Documents

```
GET /api/v1/documents?skip=0&limit=20&status=completed
```

### Get Document Detail

```
GET /api/v1/documents/{document_id}
```

Returns full document metadata, extracted text, and chunk previews.

### Delete Document

```
DELETE /api/v1/documents/{document_id}
```

Removes the document and all associated chunks.

### Search by Excerpt

```
POST /api/v1/search/excerpt
```

```json
{
  "excerpt": "neural networks applied to image recognition",
  "top_k": 5,
  "similarity_threshold": 0.3
}
```

Returns documents ranked by how closely their content matches the given text.

### Search by Idea

```
POST /api/v1/search/idea
```

```json
{
  "idea": "machine learning in healthcare",
  "top_k": 5,
  "similarity_threshold": 0.3
}
```

Claude first expands the idea into a detailed description, then searches. The response includes `expanded_query` so you can see what was generated.

### Search Response Format

Both search endpoints return:

```json
{
  "query": "machine learning in healthcare",
  "search_type": "idea",
  "expanded_query": "Machine learning in healthcare encompasses...",
  "total_results": 2,
  "results": [
    {
      "document_id": "...",
      "filename": "research-paper.pdf",
      "file_type": "pdf",
      "best_similarity_score": 0.91,
      "matching_chunks": [
        {
          "chunk_id": "...",
          "chunk_index": 3,
          "content": "Preview of matching content...",
          "similarity_score": 0.91,
          "page_number": 4
        }
      ]
    }
  ]
}
```

## Project Structure

```
app/
  main.py                       # FastAPI app, lifespan, CORS
  config.py                     # Settings from environment variables
  db/
    base.py                     # SQLAlchemy DeclarativeBase
    session.py                  # Async engine and session
  models/
    document.py                 # Document table (metadata, status, text)
    chunk.py                    # DocumentChunk table (content + vector)
  schemas/
    document.py                 # Request/response models for documents
    search.py                   # Request/response models for search
  api/
    router.py                   # Route registration
    endpoints/
      upload.py                 # POST /documents/upload
      documents.py              # GET/DELETE /documents
      search.py                 # POST /search/excerpt, /search/idea
  services/
    document_processor.py       # Pipeline orchestrator
    pdf_service.py              # PDF text extraction (pdfplumber + Vision fallback)
    image_service.py            # Claude Vision image analysis
    chunking_service.py         # Token-based text splitting
    embedding_service.py        # OpenAI embeddings with batching
    search_service.py           # pgvector cosine similarity queries
    claude_service.py           # Idea expansion via Claude
  core/
    exceptions.py               # Custom HTTP exceptions
    dependencies.py             # Service injection
```

## Configuration

All settings are loaded from environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `DATABASE_URL` | `postgresql+asyncpg://milion:milion_secret@db:5432/milion_db` | PostgreSQL connection string |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model |
| `EMBEDDING_DIMENSIONS` | `1536` | Embedding vector size |
| `CLAUDE_MODEL` | `claude-sonnet-4-20250514` | Claude model for vision and idea expansion |
| `CHUNK_SIZE` | `512` | Target tokens per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap tokens between chunks |

## Running Tests

```bash
pip install -e ".[dev]"
pytest
```

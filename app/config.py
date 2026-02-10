from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://milion:milion_secret@db:5432/milion_db"
    postgres_user: str = "milion"
    postgres_password: str = "milion_secret"
    postgres_db: str = "milion_db"

    # API Keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # Embedding
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    # Claude
    claude_model: str = "claude-sonnet-4-20250514"

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 50

    # Upload
    upload_dir: str = "/code/uploads"

    # App
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()

"""Central settings for Verity.

Values come from environment variables prefixed VERITY_ or from a .env file.
LangSmith is configured through its own standard variables (LANGSMITH_TRACING,
LANGSMITH_API_KEY, LANGSMITH_PROJECT), which LangChain reads directly, so they
are intentionally not duplicated here.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ModelProfile = Literal["test", "full"]

# "test" = fast iteration and node-level tests, "full" = complete flow runs.
MODEL_BY_PROFILE: dict[ModelProfile, str] = {
    "test": "qwen3:4b",
    "full": "qwen3:8b",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VERITY_",
        env_file=".env",
        extra="ignore",
    )

    # --- models (local, served by Ollama) ---
    model_profile: ModelProfile = "test"
    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "nomic-embed-text"
    num_ctx: int = 8192  # Ollama's default context is too small for RAG prompts
    generation_reasoning: bool = False  # Qwen3 thinking mode for generate only

    # --- graph behavior ---
    max_retries: int = 2  # rewrite loops before abstaining
    retrieval_k: int = 5  # chunks fetched per retrieval
    min_relevant_chunks: int = 1  # graded chunks needed before generating
    web_max_results: int = 5  # results fetched per web search

    # --- ingestion ---
    chunk_size: int = 1000
    chunk_overlap: int = 150
    documents_dir: str = "Data"  # the only folder the load_document tool may read from
    max_upload_mb: int = 25  # largest file /ingest accepts

    # --- vector store (pgvector locally, RDS pgvector on AWS) ---
    pg_dsn: str = "postgresql+psycopg://Chris:verity1234@localhost:5432/verity"
    collection_name: str = "verity_docs"

    @property
    def chat_model(self) -> str:
        return MODEL_BY_PROFILE[self.model_profile]

    @property
    def pg_conninfo(self) -> str:
        """DSN for psycopg and the checkpointer (SQLAlchemy's "+psycopg" marker removed)."""
        return self.pg_dsn.replace("postgresql+psycopg://", "postgresql://", 1)

    @property
    def upload_path(self) -> Path:
        """Where /ingest stores uploaded files."""
        return Path(self.documents_dir) / "documents"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def _debug() -> None:
    """Show where each setting comes from. Run: uv run python -m verity.config"""
    import os
    from pathlib import Path

    from dotenv import dotenv_values
    from sqlalchemy.engine import make_url

    env_path = Path(".env").resolve()
    print(f"Looking for .env at: {env_path} (exists: {env_path.exists()})\n")

    settings = get_settings()
    file_values = dotenv_values(env_path) if env_path.exists() else {}
    known = {f"VERITY_{name.upper()}" for name in Settings.model_fields}

    for name in Settings.model_fields:
        key = f"VERITY_{name.upper()}"
        value = getattr(settings, name)
        if key in os.environ:
            source = "shell environment"  # overrides .env
        elif key in file_values:
            source = ".env"
        else:
            source = "default"
        if name == "pg_dsn":
            value = make_url(value).render_as_string(hide_password=True)
        print(f"{key:28} {source:18} {value}")

    unknown = [k for k in file_values if k.startswith("VERITY_") and k not in known]
    if unknown:
        print("\nIgnored keys in .env (typo?):", ", ".join(unknown))


if __name__ == "__main__":
    _debug()

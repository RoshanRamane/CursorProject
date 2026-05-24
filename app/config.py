from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2:3b"
    ollama_embed_model: str = "nomic-embed-text"

    chroma_path: str = "./data/chroma"
    upload_dir: str = "./data/uploads"
    chroma_collection: str = "documents"

    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k: int = 5

    host: str = "0.0.0.0"
    port: int = 8000

    @property
    def chroma_path_resolved(self) -> Path:
        return Path(self.chroma_path).resolve()

    @property
    def upload_dir_resolved(self) -> Path:
        return Path(self.upload_dir).resolve()


settings = Settings()

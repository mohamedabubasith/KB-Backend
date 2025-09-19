import os
from pathlib import Path
from typing import Optional

from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    # Database
    database_url: str = Field(default="sqlite:///./knowledge_base.db", env="DATABASE_URL")
    
    # Storage
    storage_path: str = Field(default="./storage", env="STORAGE_PATH")
    parsed_docs_path: str = Field(default="./storage/parsed_docs", env="PARSED_DOCS_PATH")
    uploads_path: str = Field(default="./storage/uploads", env="UPLOADS_PATH")
    
    # Embedding Configuration
    transformer_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2", 
        env="TRANSFORMER_MODEL_NAME"
    )
    model_max_size: int = Field(default=512, env="MODEL_MAX_SIZE")
    chunking_max_token_size: int = Field(default=256, env="CHUNKING_MAX_TOKEN_SIZE")
    chunk_size_ratio: float = Field(default=0.8, env="CHUNK_SIZE_RATIO")
    overlap_ratio: float = Field(default=0.2, env="OVERLAP_RATIO")
    
    # ChromaDB
    chroma_persist_dir: str = Field(default="./storage/chroma_db", env="CHROMA_PERSIST_DIR")
    
    # API
    api_title: str = Field(default="Knowledge Base API", env="API_TITLE")
    api_version: str = Field(default="1.0.0", env="API_VERSION")
    api_description: str = Field(
        default="FastAPI-based knowledge base system", 
        env="API_DESCRIPTION"
    )
    
    # Security
    secret_key: str = Field(default="your-secret-key-here", env="SECRET_KEY")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Create settings instance
settings = Settings()

# Ensure directories exist
Path(settings.storage_path).mkdir(exist_ok=True)
Path(settings.parsed_docs_path).mkdir(parents=True, exist_ok=True)
Path(settings.uploads_path).mkdir(parents=True, exist_ok=True)
Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# Base schemas
class BaseSchema(BaseModel):
    class Config:
        from_attributes = True


# Parse Job Schemas
class ParseJobCreate(BaseSchema):
    filename: str
    original_filename: str


class ParseJobResponse(BaseSchema):
    id: int
    filename: str
    original_filename: str
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    parsed_filename: Optional[str] = None
    parsed_path: Optional[str] = None


class ParseJobList(BaseSchema):
    jobs: List[ParseJobResponse]
    total: int


# Index Schemas
class IndexCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class IndexResponse(BaseSchema):
    id: int
    name: str
    description: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
    chroma_collection_name: Optional[str] = None
    total_chunks: int = 0
    total_documents: int = 0


class IndexList(BaseSchema):
    indices: List[IndexResponse]
    total: int


# Index Document Schemas
class IndexDocumentAdd(BaseSchema):
    parse_job_ids: List[int]


class IndexDocumentResponse(BaseSchema):
    id: int
    index_id: int
    parse_job_id: int
    status: str
    created_at: datetime
    parse_job: ParseJobResponse


# API Key Schemas
class APIKeyCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)


class APIKeyResponse(BaseSchema):
    id: int
    key: str  # Only returned on creation
    name: str
    is_active: bool
    created_at: datetime
    last_used: Optional[datetime] = None
    usage_count: int


class APIKeyList(BaseSchema):
    keys: List[APIKeyResponse]
    total: int


# Search Schemas
class SearchQuery(BaseSchema):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=100)
    index_name: Optional[str] = None


class SearchResult(BaseSchema):
    content: str
    metadata: dict
    score: float
    source_document: str


class SearchResponse(BaseSchema):
    results: List[SearchResult]
    total: int
    query: str


# File Upload Response
class FileUploadResponse(BaseSchema):
    job_id: int
    filename: str
    status: str
    message: str
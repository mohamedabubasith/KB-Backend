from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

from app.core.config import settings

# Database setup
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class IndexStatus(str, Enum):
    IDLE = "idle"
    SYNCING = "syncing"
    COMPLETE = "complete"
    ERROR = "error"


class ParseJob(Base):
    __tablename__ = "parse_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    status = Column(String, default=JobStatus.PENDING)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Parsed file information
    parsed_filename = Column(String)  # The generated MD filename
    parsed_path = Column(String)      # Full path to parsed MD file
    
    # Relationships
    index_documents = relationship("IndexDocument", back_populates="parse_job")


class Index(Base):
    __tablename__ = "indices"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False, index=True)
    description = Column(Text)
    status = Column(String, default=IndexStatus.IDLE)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # ChromaDB collection name
    chroma_collection_name = Column(String, unique=True)
    
    # Relationships
    documents = relationship("IndexDocument", back_populates="index")
    
    # Index statistics
    total_chunks = Column(Integer, default=0)
    total_documents = Column(Integer, default=0)


class IndexDocument(Base):
    __tablename__ = "index_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    index_id = Column(Integer, ForeignKey("indices.id"))
    parse_job_id = Column(Integer, ForeignKey("parse_jobs.id"))
    status = Column(String, default="pending")  # pending, indexed, error
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    index = relationship("Index", back_populates="documents")
    parse_job = relationship("ParseJob", back_populates="index_documents")


class APIKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key_hash = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime)
    usage_count = Column(Integer, default=0)


# Create tables
def create_tables():
    Base.metadata.create_all(bind=engine)


# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
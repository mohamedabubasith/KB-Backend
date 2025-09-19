import asyncio
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.database import Index, IndexDocument, ParseJob, IndexStatus, get_db
from app.models.schemas import IndexResponse, SearchResponse, SearchResult
from app.utils.chunking import HybridChunker


class IndexService:
    def __init__(self):
        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(settings.transformer_model_name)
        self.chunker = HybridChunker()
    
    async def create_index(self, name: str, description: Optional[str], db: Session) -> Index:
        """Create a new index."""
        # Generate unique collection name
        collection_name = f"{name}_{uuid.uuid4().hex[:8]}"
        
        # Create index in database
        index = Index(
            name=name,
            description=description,
            chroma_collection_name=collection_name
        )
        db.add(index)
        db.commit()
        db.refresh(index)
        
        # Create ChromaDB collection
        self.chroma_client.create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        return index
    
    async def add_documents_to_index(self, index_id: int, parse_job_ids: List[int], db: Session) -> List[IndexDocument]:
        """Add documents to an index."""
        index = db.query(Index).filter(Index.id == index_id).first()
        if not index:
            raise ValueError(f"Index with ID {index_id} not found")
        
        documents = []
        for job_id in parse_job_ids:
            # Check if parse job exists
            parse_job = db.query(ParseJob).filter(ParseJob.id == job_id).first()
            if not parse_job or parse_job.status != "completed":
                continue
            
            # Check if already in index
            existing = db.query(IndexDocument).filter(
                IndexDocument.index_id == index_id,
                IndexDocument.parse_job_id == job_id
            ).first()
            
            if existing:
                continue
            
            # Create new index document
            doc = IndexDocument(
                index_id=index_id,
                parse_job_id=job_id
            )
            db.add(doc)
            documents.append(doc)
        
        db.commit()
        for doc in documents:
            db.refresh(doc)
        
        return documents
    
    async def sync_index(self, index_id: int, db: Session) -> None:
        """Sync an index by processing all pending documents."""
        index = db.query(Index).filter(Index.id == index_id).first()
        if not index:
            raise ValueError(f"Index with ID {index_id} not found")
        
        try:
            # Update index status
            index.status = IndexStatus.SYNCING
            db.commit()
            
            # Get all pending documents
            pending_docs = db.query(IndexDocument).filter(
                IndexDocument.index_id == index_id,
                IndexDocument.status == "pending"
            ).all()
            
            if not pending_docs:
                index.status = IndexStatus.COMPLETE
                db.commit()
                return
            
            # Get ChromaDB collection
            collection = self.chroma_client.get_collection(index.chroma_collection_name)
            
            # Process each document
            all_chunks = []
            for doc in pending_docs:
                try:
                    # Get parsed content
                    parse_job = doc.parse_job
                    if not parse_job.parsed_path:
                        continue
                    
                    # Read parsed markdown
                    with open(parse_job.parsed_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Chunk the content
                    chunks = self.chunker.chunk_document(
                        content,
                        metadata={
                            "source_document": parse_job.original_filename,
                            "parse_job_id": parse_job.id,
                            "index_document_id": doc.id
                        }
                    )
                    
                    # Embed chunks
                    chunk_texts = [chunk["content"] for chunk in chunks]
                    embeddings = self.embedding_model.encode(chunk_texts).tolist()
                    
                    # Store in ChromaDB
                    chunk_ids = [f"{index.chroma_collection_name}_{doc.id}_{i}" for i in range(len(chunks))]
                    metadatas = [
                        {
                            **chunk,
                            "chunk_id": chunk["id"],
                            "source_file": parse_job.original_filename
                        }
                        for chunk in chunks
                    ]
                    
                    collection.add(
                        ids=chunk_ids,
                        documents=chunk_texts,
                        embeddings=embeddings,
                        metadatas=metadatas
                    )
                    
                    # Update document status
                    doc.status = "indexed"
                    all_chunks.extend(chunks)
                    
                except Exception as e:
                    doc.status = "error"
                    print(f"Error processing document {doc.id}: {e}")
            
            # Update index statistics
            index.total_documents += len(pending_docs)
            index.total_chunks += len(all_chunks)
            index.status = IndexStatus.COMPLETE
            index.updated_at = datetime.utcnow()
            
            db.commit()
            
        except Exception as e:
            index.status = IndexStatus.ERROR
            db.commit()
            raise e
    
    async def search_index(
        self, 
        index_name: str, 
        query: str, 
        top_k: int = 5,
        db: Session = None
    ) -> SearchResponse:
        """Search an index for similar content."""
        # Get index
        if db:
            index = db.query(Index).filter(Index.name == index_name).first()
            if not index:
                raise ValueError(f"Index '{index_name}' not found")
            collection_name = index.chroma_collection_name
        else:
            # For testing, use the provided name directly
            collection_name = index_name
        
        # Get collection
        try:
            collection = self.chroma_client.get_collection(collection_name)
        except Exception:
            raise ValueError(f"Collection '{collection_name}' not found")
        
        # Embed query
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # Search
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        search_results = []
        if results["documents"] and results["documents"][0]:
            for doc, metadata, score in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                search_results.append(SearchResult(
                    content=doc,
                    metadata=metadata,
                    score=float(score),
                    source_document=metadata.get("source_file", "unknown")
                ))
        
        return SearchResponse(
            results=search_results,
            total=len(search_results),
            query=query
        )
    
    async def get_index(self, index_id: int, db: Session) -> Optional[IndexResponse]:
        """Get index by ID."""
        index = db.query(Index).filter(Index.id == index_id).first()
        if index:
            return IndexResponse.model_validate(index)
        return None
    
    async def list_indices(self, db: Session, skip: int = 0, limit: int = 100) -> List[IndexResponse]:
        """List all indices."""
        indices = db.query(Index).offset(skip).limit(limit).all()
        return [IndexResponse.model_validate(index) for index in indices]
    
    async def delete_index(self, index_id: int, db: Session) -> bool:
        """Delete an index and its collection."""
        index = db.query(Index).filter(Index.id == index_id).first()
        if not index:
            return False
        
        try:
            # Delete ChromaDB collection
            self.chroma_client.delete_collection(index.chroma_collection_name)
            
            # Delete from database
            db.delete(index)
            db.commit()
            
            return True
        except Exception:
            return False


# Global index service instance
index_service = IndexService()
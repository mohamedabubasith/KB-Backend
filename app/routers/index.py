from typing import List
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_api_key
from app.models.database import get_db
from app.models.schemas import (
    IndexCreate, IndexResponse, IndexList, IndexDocumentAdd, 
    IndexDocumentResponse, SearchQuery, SearchResponse
)
from app.services.index_service import index_service

router = APIRouter(prefix="/index", tags=["index"])


@router.post("/", response_model=IndexResponse)
async def create_index(
    index: IndexCreate,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Create a new index."""
    try:
        new_index = await index_service.create_index(
            name=index.name,
            description=index.description,
            db=db
        )
        return new_index
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=IndexList)
async def list_indices(
    skip: int = 0,
    limit: int = 100,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """List all indices."""
    indices = await index_service.list_indices(db, skip=skip, limit=limit)
    return IndexList(indices=indices, total=len(indices))


@router.get("/{index_id}", response_model=IndexResponse)
async def get_index(
    index_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Get a specific index by ID."""
    index = await index_service.get_index(index_id, db)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found"
        )
    return index


@router.post("/{index_id}/documents", response_model=List[IndexDocumentResponse])
async def add_documents_to_index(
    index_id: int,
    document_request: IndexDocumentAdd,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Add parsed documents to an index."""
    try:
        documents = await index_service.add_documents_to_index(
            index_id=index_id,
            parse_job_ids=document_request.parse_job_ids,
            db=db
        )
        return documents
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{index_id}/sync")
async def sync_index(
    index_id: int,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Trigger index synchronization (async)."""
    def sync_task():
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(index_service.sync_index(index_id, db))
        loop.close()
    
    background_tasks.add_task(sync_task)
    
    return {"message": "Index sync started", "index_id": index_id}


@router.post("/search", response_model=SearchResponse)
async def search_indices(
    search_query: SearchQuery,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Search across indices."""
    try:
        results = await index_service.search_index(
            index_name=search_query.index_name,
            query=search_query.query,
            top_k=search_query.top_k,
            db=db
        )
        return results
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{index_id}")
async def delete_index(
    index_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Delete an index."""
    success = await index_service.delete_index(index_id, db)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found"
        )
    
    return {"message": f"Index {index_id} deleted successfully"}
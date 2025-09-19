from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_api_key
from app.models.database import get_db
from app.models.schemas import APIKeyCreate, APIKeyResponse, APIKeyList
from app.services.api_key_service import api_key_service

router = APIRouter(prefix="/keys", tags=["api-keys"])


@router.post("/", response_model=APIKeyResponse)
async def create_api_key(
    key_request: APIKeyCreate,
    api_key: str = Depends(get_api_key),  # Require auth to create keys
    db: Session = Depends(get_db)
):
    """Create a new API key."""
    try:
        _, response = await api_key_service.create_key(key_request.name, db)
        return response
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=APIKeyList)
async def list_api_keys(
    skip: int = 0,
    limit: int = 100,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """List all API keys."""
    keys = await api_key_service.list_keys(db, skip=skip, limit=limit)
    return APIKeyList(keys=keys, total=len(keys))


@router.get("/{key_id}", response_model=APIKeyResponse)
async def get_api_key(
    key_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Get a specific API key by ID."""
    key = await api_key_service.get_key_by_id(key_id, db)
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key {key_id} not found"
        )
    return key


@router.delete("/{key_id}")
async def revoke_api_key(
    key_id: int,
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Revoke (deactivate) an API key."""
    success = await api_key_service.revoke_key(key_id, db)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"API key {key_id} not found"
        )
    
    return {"message": f"API key {key_id} revoked successfully"}


@router.get("/validate/test")
async def validate_key_test(
    api_key: str = Depends(get_api_key),
    db: Session = Depends(get_db)
):
    """Test endpoint to validate your API key."""
    return {"valid": True, "message": "API key is valid"}
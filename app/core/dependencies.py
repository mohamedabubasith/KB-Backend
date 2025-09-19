from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.models.database import get_db
from app.services.api_key_service import api_key_service

security = HTTPBearer()


async def get_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> str:
    """
    Validate API key from Authorization header.
    
    Expected format: Bearer <api_key>
    """
    api_key = credentials.credentials
    
    # Validate the key
    key_record = await api_key_service.validate_key(api_key, db)
    if not key_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key"
        )
    
    return api_key


async def get_optional_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[str]:
    """
    Optional API key validation for endpoints that might not require auth.
    """
    try:
        return await get_api_key(credentials, db)
    except HTTPException:
        return None
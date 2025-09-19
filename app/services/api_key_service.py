import bcrypt
import secrets
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.database import APIKey
from app.models.schemas import APIKeyResponse


class APIKeyService:
    def __init__(self):
        pass
    
    def generate_api_key(self) -> str:
        """Generate a secure API key."""
        return f"kb_{secrets.token_urlsafe(32)}"
    
    def hash_api_key(self, api_key: str) -> str:
        """Hash an API key using bcrypt."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(api_key.encode('utf-8'), salt).decode('utf-8')
    
    def verify_api_key(self, api_key: str, hashed_key: str) -> bool:
        """Verify an API key against its hash."""
        return bcrypt.checkpw(api_key.encode('utf-8'), hashed_key.encode('utf-8'))
    
    async def create_key(self, name: str, db: Session) -> tuple[str, APIKeyResponse]:
        """Create a new API key."""
        api_key = self.generate_api_key()
        key_hash = self.hash_api_key(api_key)
        
        db_key = APIKey(
            key_hash=key_hash,
            name=name
        )
        db.add(db_key)
        db.commit()
        db.refresh(db_key)
        
        response = APIKeyResponse.model_validate(db_key)
        response.key = api_key  # Include the actual key only on creation
        
        return api_key, response
    
    async def list_keys(self, db: Session, skip: int = 0, limit: int = 100) -> List[APIKeyResponse]:
        """List all API keys."""
        keys = db.query(APIKey).offset(skip).limit(limit).all()
        return [APIKeyResponse.model_validate(key) for key in keys]
    
    async def revoke_key(self, key_id: int, db: Session) -> bool:
        """Revoke (deactivate) an API key."""
        key = db.query(APIKey).filter(APIKey.id == key_id).first()
        if key:
            key.is_active = False
            db.commit()
            return True
        return False
    
    async def validate_key(self, api_key: str, db: Session) -> Optional[APIKey]:
        """Validate an API key."""
        # Get all active keys
        active_keys = db.query(APIKey).filter(APIKey.is_active == True).all()
        
        # Check against each key
        for key in active_keys:
            if self.verify_api_key(api_key, key.key_hash):
                # Update usage
                key.last_used = datetime.utcnow()
                key.usage_count += 1
                db.commit()
                return key
        
        return None
    
    async def get_key_by_id(self, key_id: int, db: Session) -> Optional[APIKeyResponse]:
        """Get API key by ID."""
        key = db.query(APIKey).filter(APIKey.id == key_id).first()
        if key:
            return APIKeyResponse.model_validate(key)
        return None


# Global API key service instance
api_key_service = APIKeyService()
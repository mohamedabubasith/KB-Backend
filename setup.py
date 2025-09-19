#!/usr/bin/env python3
"""
Setup script for Knowledge Base System
Initializes the database and creates a sample API key
"""

import os
import sys
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy.orm import sessionmaker
from app.models.database import engine, APIKey
from app.services.api_key_service import api_key_service


def create_sample_api_key():
    """Create a sample API key for initial use."""
    Session = sessionmaker(bind=engine)
    db = Session()
    
    try:
        # Check if any keys exist
        existing_keys = db.query(APIKey).count()
        if existing_keys == 0:
            # Create sample key
            api_key, response = api_key_service.create_key("sample-key", db)
            print(f"Sample API key created: {api_key}")
            print("⚠️  Save this key securely - it won't be shown again!")
            return api_key
        else:
            print("API keys already exist. Use existing keys or create new ones via the API.")
            return None
    
    except Exception as e:
        print(f"Error creating sample API key: {e}")
        return None
    
    finally:
        db.close()


def main():
    """Main setup function."""
    print("🚀 Setting up Knowledge Base System...")
    
    # Ensure storage directories exist
    from app.core.config import settings
    Path(settings.storage_path).mkdir(exist_ok=True)
    Path(settings.parsed_docs_path).mkdir(parents=True, exist_ok=True)
    Path(settings.uploads_path).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
    
    # Create database tables
    from app.models.database import create_tables
    create_tables()
    print("✅ Database tables created successfully")
    
    # Create sample API key
    sample_key = create_sample_api_key()
    
    print("\n📋 Setup complete!")
    print("\nNext steps:")
    print("1. Start the server: python main.py")
    print("2. Access API documentation: http://localhost:8000/docs")
    if sample_key:
        print(f"3. Use this sample API key: {sample_key}")
    print("\n📖 Read README.md for detailed usage instructions")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Simple test script to verify the knowledge base system
"""

import requests
import json
import os
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
API_KEY = None  # Will be set during testing

def test_health():
    """Test health endpoint."""
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"✅ Health check: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_create_api_key():
    """Test API key creation."""
    global API_KEY
    
    try:
        # First, let's check if we can create a key
        # In a real scenario, you might need an initial key
        response = requests.post(
            f"{BASE_URL}/keys/",
            headers={"Content-Type": "application/json"},
            json={"name": "test-key"}
        )
        
        if response.status_code == 401:
            print("⚠️  Need initial API key for testing")
            API_KEY = input("Enter API key: ").strip()
            return True
        elif response.status_code == 201:
            data = response.json()
            API_KEY = data["key"]
            print(f"✅ Created API key: {API_KEY}")
            return True
        else:
            print(f"❌ Failed to create API key: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API key test failed: {e}")
        return False

def test_list_indices():
    """Test index listing."""
    if not API_KEY:
        return False
        
    try:
        response = requests.get(
            f"{BASE_URL}/index/",
            headers={"Authorization": f"Bearer {API_KEY}"}
        )
        print(f"✅ List indices: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ List indices failed: {e}")
        return False

def test_create_index():
    """Test index creation."""
    if not API_KEY:
        return False
        
    try:
        response = requests.post(
            f"{BASE_URL}/index/",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={"name": "test-index", "description": "Test index"}
        )
        print(f"✅ Create index: {response.status_code}")
        if response.status_code == 201:
            return response.json()["id"]
        return None
    except Exception as e:
        print(f"❌ Create index failed: {e}")
        return None

def main():
    """Run all tests."""
    print("🧪 Testing Knowledge Base System...")
    
    # Test health
    if not test_health():
        print("❌ Server is not running or health check failed")
        return
    
    # Test API key creation
    if not test_create_api_key():
        print("❌ API key creation failed")
        return
    
    # Test indices
    test_list_indices()
    index_id = test_create_index()
    
    print("\n📊 Test Summary:")
    print(f"API Key: {API_KEY}")
    if index_id:
        print(f"Created index ID: {index_id}")
    
    print("\n🎯 Next steps:")
    print("1. Upload a document: POST /parser/upload")
    print("2. Add document to index: POST /index/{id}/documents")
    print("3. Sync index: POST /index/{id}/sync")
    print("4. Search: POST /index/search")

if __name__ == "__main__":
    main()
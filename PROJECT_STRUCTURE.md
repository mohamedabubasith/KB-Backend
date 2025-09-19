# Complete Project Structure

```
knowledge_base/
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment configuration
│   │   └── dependencies.py        # FastAPI dependencies & auth
│   ├── models/
│   │   ├── __init__.py
│   │   ├── database.py            # SQLAlchemy models & database setup
│   │   └── schemas.py             # Pydantic schemas for API
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── parser.py              # Document parsing endpoints
│   │   ├── index.py               # Index management endpoints
│   │   └── api_keys.py            # API key management endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── parser_service.py      # Document parsing logic
│   │   ├── index_service.py       # Indexing & search logic
│   │   └── api_key_service.py     # API key management logic
│   └── utils/
│       ├── __init__.py
│       └── chunking.py            # Hybrid chunking utilities
├── storage/
│   ├── parsed_docs/               # Parsed markdown files
│   ├── uploads/                   # Temporary uploaded files
│   └── chroma_db/                 # ChromaDB vector storage
├── tests/                         # Test files (empty for now)
├── main.py                        # FastAPI application entry point
├── setup.py                       # Initial setup script
├── test_system.py                 # System verification script
├── requirements.txt               # Python dependencies
├── requirements-pinned.txt        # Pinned version dependencies
├── .env.example                   # Environment variables template
├── README.md                      # Comprehensive documentation
├── PROJECT_STRUCTURE.md           # This file
├── Dockerfile                     # Docker container configuration
├── docker-compose.yml             # Docker Compose setup
└── todo.md                        # Development checklist
```

## Key Components

### 1. Parser Component
- **File Upload**: Multi-part form data support
- **Docling Integration**: OCR-enabled document parsing
- **Async Processing**: Background job queue
- **Job Tracking**: Real-time status monitoring
- **Local Storage**: Markdown file persistence

### 2. Indexing Component
- **Hybrid Chunking**: Tiktoken-based with semantic boundaries
- **Vector Embeddings**: Hugging Face transformers
- **ChromaDB**: High-capacity vector storage
- **Index Management**: CRUD operations for indices
- **Search**: Semantic similarity search

### 3. API Key Management
- **Secure Generation**: Cryptographically secure
- **Hash Storage**: BCrypt-based security
- **Lifecycle**: Create, list, revoke, validate
- **Usage Tracking**: Monitor API usage

### 4. Configuration
- **Environment Variables**: All settings configurable
- **Chunking Parameters**: Tunable for different use cases
- **Multilingual Support**: Tamil, Arabic, and more
- **Database**: SQLite with SQLAlchemy ORM

## Quick Start Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Setup system
python setup.py

# Start server
python main.py

# Test system
python test_system.py

# Docker deployment
docker-compose up --build
```
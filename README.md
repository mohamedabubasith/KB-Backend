# Knowledge Base System - FastAPI Backend

A comprehensive FastAPI-based knowledge base system with document parsing, indexing, and vector search capabilities. Features multilingual support, OCR, and secure API key management.

## Features

### Parser Component
- **Multi-format Document Parsing**: Supports PDF, DOCX, PPTX, XLSX, images, HTML, and TXT files
- **OCR Support**: Automatic text extraction from images and scanned documents
- **Async Processing**: Background job queue for document processing
- **Job Tracking**: Real-time status monitoring for parsing jobs
- **Markdown Export**: All documents converted to clean Markdown format

### Indexing Component
- **Hybrid Chunking**: Intelligent text splitting with configurable chunk sizes and overlaps
- **Vector Embeddings**: Uses Sentence Transformers for semantic search
- **ChromaDB Integration**: High-capacity vector database for embeddings
- **Index Management**: Create, update, and manage multiple indices
- **Multilingual Support**: Handles Tamil, Arabic, and other languages

### API Key Management
- **Secure Key Generation**: Cryptographically secure API keys
- **Key Lifecycle**: Create, list, revoke, and validate keys
- **Usage Tracking**: Monitor API key usage and last access time
- **Hash-based Security**: Keys stored securely using bcrypt

## Quick Start

### 1. Installation

```bash
# Clone or extract the project
cd knowledge_base

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Copy the example environment file and configure:

```bash
cp .env.example .env
```

Edit `.env` file with your settings:

```env
# Database
DATABASE_URL=sqlite:///./knowledge_base.db

# Storage paths
STORAGE_PATH=./storage
PARSED_DOCS_PATH=./storage/parsed_docs
UPLOADS_PATH=./storage/uploads

# Embedding Configuration
TRANSFORMER_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
MODEL_MAX_SIZE=512
CHUNKING_MAX_TOKEN_SIZE=256
CHUNK_SIZE_RATIO=0.8
OVERLAP_RATIO=0.2

# ChromaDB
CHROMA_PERSIST_DIR=./storage/chroma_db

# Security
SECRET_KEY=your-secret-key-here-change-in-production
```

### 3. Database Setup

The database will be created automatically on first run. The system uses SQLite by default.

### 4. Start the Server

```bash
# Development mode with auto-reload
python main.py

# Or using uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

## API Usage Guide

### Authentication

All endpoints (except health check) require API key authentication:
- Use Bearer token authentication
- Include in Authorization header: `Bearer your-api-key`

### 1. Create Your First API Key

```bash
# Create a new API key
curl -X POST "http://localhost:8000/keys/" \
  -H "Authorization: Bearer your-initial-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-first-key"}'
```

Note: For the first key, you might need to bootstrap or use a temporary setup.

### 2. Upload Documents

```bash
# Upload documents for parsing
curl -X POST "http://localhost:8000/parser/upload" \
  -H "Authorization: Bearer your-api-key" \
  -F "files=@document.pdf" \
  -F "files=@another.docx"
```

### 3. Create an Index

```bash
# Create a new index
curl -X POST "http://localhost:8000/index/" \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-knowledge-base", "description": "Main knowledge base"}'
```

### 4. Add Documents to Index

```bash
# Add parsed documents to index
curl -X POST "http://localhost:8000/index/1/documents" \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"parse_job_ids": [1, 2, 3]}'
```

### 5. Sync the Index

```bash
# Trigger index synchronization
curl -X POST "http://localhost:8000/index/1/sync" \
  -H "Authorization: Bearer your-api-key"
```

### 6. Search Your Knowledge Base

```bash
# Search for content
curl -X POST "http://localhost:8000/index/search" \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning fundamentals", "top_k": 5, "index_name": "my-knowledge-base"}'
```

## API Endpoints Reference

### Parser Endpoints
- `POST /parser/upload` - Upload documents for parsing
- `GET /parser/jobs` - List parse jobs
- `GET /parser/jobs/{id}` - Get job status
- `GET /parser/jobs/{id}/download` - Download parsed file

### Index Endpoints
- `POST /index/` - Create new index
- `GET /index/` - List all indices
- `GET /index/{id}` - Get index details
- `POST /index/{id}/documents` - Add documents to index
- `POST /index/{id}/sync` - Sync index (process documents)
- `DELETE /index/{id}` - Delete index
- `POST /index/search` - Search across indices

### API Key Management
- `POST /keys/` - Create new API key
- `GET /keys/` - List API keys
- `GET /keys/{id}` - Get key details
- `DELETE /keys/{id}` - Revoke key
- `GET /keys/validate/test` - Test key validity

## Configuration Guide

### Chunking Configuration

The system uses intelligent chunking based on these parameters:

- **MODEL_MAX_SIZE**: Maximum tokens the embedding model can handle (default: 512)
- **CHUNKING_MAX_TOKEN_SIZE**: Absolute maximum tokens per chunk (default: 256)
- **CHUNK_SIZE_RATIO**: Scale chunk size relative to model max (default: 0.8 = 80%)
- **OVERLAP_RATIO**: Overlap between chunks (default: 0.2 = 20%)

### Example Configurations

For different use cases:

**Research Papers**:
```env
CHUNKING_MAX_TOKEN_SIZE=512
CHUNK_SIZE_RATIO=0.9
OVERLAP_RATIO=0.3
```

**Short Documents**:
```env
CHUNKING_MAX_TOKEN_SIZE=128
CHUNK_SIZE_RATIO=0.6
OVERLAP_RATIO=0.1
```

## Multilingual Support

The system supports multiple languages including:
- English
- Tamil (தமிழ்)
- Arabic (العربية)
- And other languages supported by the embedding model

The default embedding model (`sentence-transformers/all-MiniLM-L6-v2`) provides good multilingual support.

## Development

### Project Structure
```
knowledge_base/
├── app/
│   ├── core/
│   │   ├── config.py         # Configuration management
│   │   └── dependencies.py   # FastAPI dependencies
│   ├── models/
│   │   ├── database.py       # SQLAlchemy models
│   │   └── schemas.py        # Pydantic schemas
│   ├── routers/
│   │   ├── parser.py         # Parser endpoints
│   │   ├── index.py          # Index endpoints
│   │   └── api_keys.py       # API key endpoints
│   ├── services/
│   │   ├── parser_service.py # Document parsing logic
│   │   ├── index_service.py  # Indexing and search logic
│   │   └── api_key_service.py # API key management
│   └── utils/
│       └── chunking.py       # Hybrid chunking utilities
├── storage/
│   ├── parsed_docs/          # Parsed markdown files
│   ├── uploads/              # Temporary uploaded files
│   └── chroma_db/            # ChromaDB vector storage
├── main.py                   # FastAPI application entry point
├── requirements.txt          # Python dependencies
└── README.md                # This file
```

### Adding New File Types

To support additional file types, modify the `DocumentConverter` initialization in `parser_service.py`:

```python
allowed_formats=[
    InputFormat.PDF,
    InputFormat.DOCX,
    InputFormat.PPTX,
    InputFormat.XLSX,
    # Add new formats here
]
```

### Custom Embedding Models

To use a different embedding model:

1. Update `TRANSFORMER_MODEL_NAME` in `.env`
2. Ensure the model supports your language requirements
3. Adjust chunking parameters if needed

Example multilingual models:
- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- `sentence-transformers/distiluse-base-multilingual-cased-v2`

## Troubleshooting

### Common Issues

**1. Import Errors**
```bash
# Ensure all dependencies are installed
pip install -r requirements.txt --upgrade
```

**2. Database Issues**
```bash
# Reset database (will lose all data)
rm knowledge_base.db
python main.py  # Will recreate on startup
```

**3. Storage Issues**
```bash
# Ensure storage directories exist
mkdir -p storage/{parsed_docs,uploads,chroma_db}
```

**4. Memory Issues with Large Documents**
- Reduce `CHUNKING_MAX_TOKEN_SIZE`
- Use smaller `CHUNK_SIZE_RATIO`
- Process documents in smaller batches

### Performance Tips

1. **For Large Documents**: Process documents in batches
2. **For Many Indices**: Use descriptive names and organize by topic
3. **For Search Performance**: Keep indices focused on specific topics
4. **For Storage**: Regular cleanup of old parsed files

## Security Considerations

- API keys are hashed using bcrypt
- File uploads are validated for type and size
- Database connections use SQLAlchemy's connection pooling
- CORS is configured for development (adjust for production)

## License

This project is provided as-is for educational and development purposes.
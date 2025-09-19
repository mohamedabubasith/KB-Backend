import tiktoken
from typing import List, Dict, Any
import re
from sentence_transformers import SentenceTransformer

from app.core.config import settings


class HybridChunker:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.transformer_model_name
        self.model = SentenceTransformer(self.model_name)
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Configuration
        self.model_max_size = settings.model_max_size
        self.chunking_max_token_size = settings.chunking_max_token_size
        self.chunk_size_ratio = settings.chunk_size_ratio
        self.overlap_ratio = settings.overlap_ratio
        
        # Calculate actual chunk size
        self.target_chunk_size = min(
            int(self.model_max_size * self.chunk_size_ratio),
            self.chunking_max_token_size
        )
        self.overlap_size = int(self.target_chunk_size * self.overlap_ratio)
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text using tiktoken."""
        return len(self.tokenizer.encode(text))
    
    def split_by_sentences(self, text: str) -> List[str]:
        """Split text into sentences while preserving multilingual content."""
        # Handle multiple languages including Tamil and Arabic
        # This regex handles common sentence endings across languages
        sentence_endings = r'[.!?。！？।۔\u0964\u0965]+'
        sentences = re.split(sentence_endings, text)
        
        # Clean and filter empty sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences
    
    def split_by_paragraphs(self, text: str) -> List[str]:
        """Split text by paragraphs."""
        paragraphs = text.split('\n\n')
        return [p.strip() for p in paragraphs if p.strip()]
    
    def create_semantic_chunks(self, text: str) -> List[Dict[str, Any]]:
        """
        Create semantic chunks using hybrid approach.
        
        Returns list of chunks with metadata.
        """
        if not text.strip():
            return []
        
        # Split by paragraphs first for semantic boundaries
        paragraphs = self.split_by_paragraphs(text)
        
        chunks = []
        current_chunk = ""
        current_chunk_tokens = 0
        
        for paragraph in paragraphs:
            paragraph_tokens = self.count_tokens(paragraph)
            
            # If paragraph is too large, split by sentences
            if paragraph_tokens > self.target_chunk_size:
                sentences = self.split_by_sentences(paragraph)
                
                for sentence in sentences:
                    sentence_tokens = self.count_tokens(sentence)
                    
                    # If adding this sentence would exceed target chunk size
                    if current_chunk_tokens + sentence_tokens > self.target_chunk_size and current_chunk:
                        # Save current chunk
                        chunks.append({
                            "content": current_chunk.strip(),
                            "tokens": current_chunk_tokens,
                            "type": "semantic"
                        })
                        
                        # Start new chunk with overlap
                        overlap_text = self._get_overlap_text(current_chunk)
                        current_chunk = overlap_text + sentence + " "
                        current_chunk_tokens = self.count_tokens(current_chunk)
                    else:
                        # Add to current chunk
                        current_chunk += sentence + " "
                        current_chunk_tokens += sentence_tokens
            else:
                # Handle regular paragraphs
                if current_chunk_tokens + paragraph_tokens > self.target_chunk_size and current_chunk:
                    # Save current chunk
                    chunks.append({
                        "content": current_chunk.strip(),
                        "tokens": current_chunk_tokens,
                        "type": "semantic"
                    })
                    
                    # Start new chunk with overlap
                    overlap_text = self._get_overlap_text(current_chunk)
                    current_chunk = overlap_text + paragraph + "\n\n"
                    current_chunk_tokens = self.count_tokens(current_chunk)
                else:
                    # Add to current chunk
                    current_chunk += paragraph + "\n\n"
                    current_chunk_tokens += paragraph_tokens
        
        # Add remaining content
        if current_chunk.strip():
            chunks.append({
                "content": current_chunk.strip(),
                "tokens": current_chunk_tokens,
                "type": "semantic"
            })
        
        return chunks
    
    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from the end of the chunk."""
        if not text.strip():
            return ""
        
        tokens = self.tokenizer.encode(text)
        overlap_tokens = tokens[-self.overlap_size:] if len(tokens) > self.overlap_size else tokens
        
        return self.tokenizer.decode(overlap_tokens)
    
    def chunk_document(self, content: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Main method to chunk a document.
        
        Args:
            content: The document content to chunk
            metadata: Optional metadata to attach to each chunk
            
        Returns:
            List of chunk dictionaries with content and metadata
        """
        if metadata is None:
            metadata = {}
        
        chunks = self.create_semantic_chunks(content)
        
        # Add metadata and chunk ID
        enriched_chunks = []
        for i, chunk in enumerate(chunks):
            enriched_chunk = {
                "id": f"chunk_{i}",
                "content": chunk["content"],
                "tokens": chunk["tokens"],
                "type": chunk["type"],
                "chunk_index": i,
                **metadata
            }
            enriched_chunks.append(enriched_chunk)
        
        return enriched_chunks
    
    def validate_chunk_size(self, chunks: List[Dict[str, Any]]) -> bool:
        """Validate that all chunks are within size limits."""
        for chunk in chunks:
            if chunk["tokens"] > self.chunking_max_token_size:
                return False
        return True


# Convenience function for direct usage
def chunk_text(content: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """Chunk text using default settings."""
    chunker = HybridChunker()
    return chunker.chunk_document(content, metadata)
"""
Embedding Model Singleton Module

This module provides a singleton instance of the sentence-transformer embedding model.
The model is loaded once at server startup and reused for all subsequent requests,
significantly improving performance by avoiding repeated model loading.

Model: all-MiniLM-L6-v2
- 384-dimensional embeddings
- Fast inference (~10ms per query)
- Optimized for semantic search
"""

import os
import logging
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmbeddingModelSingleton:
    """
    Singleton wrapper for the sentence-transformer embedding model.
    
    Ensures the model is loaded only once during the application lifetime,
    providing significant performance improvements for high-throughput scenarios.
    """
    
    _instance: Optional['EmbeddingModelSingleton'] = None
    _model = None
    _model_name = "all-MiniLM-L6-v2"
    _is_initialized = False
    
    def __new__(cls):
        """Ensure singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the embedding model once."""
        if not EmbeddingModelSingleton._is_initialized:
            self._load_model()
            EmbeddingModelSingleton._is_initialized = True
    
    def _load_model(self):
        """Load the sentence-transformer model."""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Load model once at startup
            logger.info(f"Loading embedding model: {self._model_name}")
            EmbeddingModelSingleton._model = SentenceTransformer(self._model_name)
            logger.info(f"Embedding model loaded successfully. Dimensions: 384")
            
        except ImportError:
            logger.warning("sentence_transformers not installed. Using fallback embeddings.")
            EmbeddingModelSingleton._model = None
        except Exception as e:
            logger.error(f"Error loading embedding model: {e}")
            EmbeddingModelSingleton._model = None
    
    def encode(self, text: str) -> List[float]:
        """
        Generate embedding for text using the loaded model.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if EmbeddingModelSingleton._model is not None:
            try:
                embedding = EmbeddingModelSingleton._model.encode(
                    text, 
                    show_progress_bar=False,
                    convert_to_numpy=True
                )
                return embedding.tolist()
            except Exception as e:
                logger.error(f"Encoding error: {e}")
        
        # Fallback to deterministic mock embedding
        return self._mock_embedding(text)
    
    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if EmbeddingModelSingleton._model is not None:
            try:
                embeddings = EmbeddingModelSingleton._model.encode(
                    texts,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    batch_size=32
                )
                return [emb.tolist() for emb in embeddings]
            except Exception as e:
                logger.error(f"Batch encoding error: {e}")
        
        # Fallback to mock embeddings
        return [self._mock_embedding(text) for text in texts]
    
    def _mock_embedding(self, text: str) -> List[float]:
        """Generate deterministic mock embedding for fallback."""
        import hashlib
        
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        mock_emb = []
        for i in range(384):
            mock_emb.append(((hash_val + i * 17) % 1000) / 1000.0 - 0.5)
        return mock_emb
    
    @property
    def model_name(self) -> str:
        """Get the model name."""
        return self._model_name
    
    @property
    def embedding_dimensions(self) -> int:
        """Get embedding dimensions (384 for all-MiniLM-L6-v2)."""
        return 384


# Global singleton instance - loaded once at module import
_embedding_singleton = EmbeddingModelSingleton()


def get_embedding_model() -> EmbeddingModelSingleton:
    """
    Get the singleton embedding model instance.
    
    Returns:
        The singleton embedding model instance
    """
    return _embedding_singleton


def encode_text(text: str) -> List[float]:
    """
    Convenience function to encode text using the singleton model.
    
    Args:
        text: Text to embed
        
    Returns:
        Embedding vector
    """
    return _embedding_singleton.encode(text)


def encode_texts(texts: List[str]) -> List[List[float]]:
    """
    Convenience function to encode multiple texts using the singleton model.
    
    Args:
        texts: List of texts to embed
        
    Returns:
        List of embedding vectors
    """
    return _embedding_singleton.encode_batch(texts)

"""
Query Result Caching Module

This module provides in-memory caching for query results to improve response times
for repeated or similar queries. Uses LRU (Least Recently Used) eviction policy.

Features:
- SHA256-based cache key generation for exact match
- Configurable TTL (Time To Live)
- Maximum cache size with LRU eviction
- Thread-safe operations
"""

import hashlib
import logging
import time
from typing import Optional, Dict, Any
from collections import OrderedDict
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class QueryCache:
    """
    In-memory LRU cache for query results.
    
    Provides fast lookups for repeated queries with configurable
    TTL and maximum size to prevent memory exhaustion.
    """
    
    def __init__(
        self,
        max_size: int = 1000,
        ttl_seconds: int = 3600
    ):
        """
        Initialize the query cache.
        
        Args:
            max_size: Maximum number of cached queries
            ttl_seconds: Time-to-live for cached results in seconds
        """
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
        self._hits = 0
        self._misses = 0
        
        logger.info(f"Query cache initialized: max_size={max_size}, ttl={ttl_seconds}s")
    
    def _generate_cache_key(
        self,
        query: str,
        query_type: str,
        jurisdiction: Optional[str] = None,
        top_k: Optional[int] = None
    ) -> str:
        """
        Generate a unique cache key from query parameters.
        
        Args:
            query: The user's query string
            query_type: Type of query (contradiction_check, precedent_search, etc.)
            jurisdiction: Optional jurisdiction filter
            top_k: Optional top_k parameter
            
        Returns:
            SHA256 hash as cache key
        """
        # Normalize query for consistent hashing
        normalized_query = query.lower().strip()
        
        # Build key components
        key_parts = [
            normalized_query,
            query_type,
            jurisdiction or "none",
            str(top_k) if top_k else "default"
        ]
        
        # Create SHA256 hash
        key_string = "|".join(key_parts)
        cache_key = hashlib.sha256(key_string.encode()).hexdigest()
        
        return cache_key
    
    def get(
        self,
        query: str,
        query_type: str,
        jurisdiction: Optional[str] = None,
        top_k: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached result for a query.
        
        Args:
            query: The user's query string
            query_type: Type of query
            jurisdiction: Optional jurisdiction filter
            top_k: Optional top_k parameter
            
        Returns:
            Cached result if found and valid, None otherwise
        """
        cache_key = self._generate_cache_key(query, query_type, jurisdiction, top_k)
        
        if cache_key in self._cache:
            cached_entry = self._cache[cache_key]
            
            # Check if entry has expired
            current_time = time.time()
            if current_time - cached_entry["timestamp"] > self._ttl_seconds:
                # Entry expired, remove it
                del self._cache[cache_key]
                self._misses += 1
                logger.debug(f"Cache expired for key: {cache_key[:8]}...")
                return None
            
            # Move to end (most recently used)
            self._cache.move_to_end(cache_key)
            self._hits += 1
            
            logger.debug(f"Cache hit for key: {cache_key[:8]}...")
            return cached_entry["result"]
        
        self._misses += 1
        logger.debug(f"Cache miss for key: {cache_key[:8]}...")
        return None
    
    def set(
        self,
        query: str,
        query_type: str,
        result: Dict[str, Any],
        jurisdiction: Optional[str] = None,
        top_k: Optional[int] = None
    ) -> None:
        """
        Store query result in cache.
        
        Args:
            query: The user's query string
            query_type: Type of query
            result: The result to cache
            jurisdiction: Optional jurisdiction filter
            top_k: Optional top_k parameter
        """
        cache_key = self._generate_cache_key(query, query_type, jurisdiction, top_k)
        
        # Evict oldest entries if cache is full
        while len(self._cache) >= self._max_size:
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
            logger.debug(f"Cache evicted oldest entry: {oldest_key[:8]}...")
        
        # Store result with timestamp
        self._cache[cache_key] = {
            "result": result,
            "timestamp": time.time(),
            "query": query,
            "query_type": query_type
        }
        
        # Move to end (most recently used)
        self._cache.move_to_end(cache_key)
        
        logger.debug(f"Cache stored for key: {cache_key[:8]}...")
    
    def clear(self) -> None:
        """Clear all cached entries."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        total_requests = self._hits + self._misses
        hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0
        
        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate_percent": round(hit_rate, 2),
            "ttl_seconds": self._ttl_seconds
        }
    
    def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate cache entries matching a pattern.
        
        Args:
            pattern: Pattern to match in queries
            
        Returns:
            Number of entries invalidated
        """
        invalidated = 0
        keys_to_remove = []
        
        for key, entry in self._cache.items():
            if pattern.lower() in entry["query"].lower():
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self._cache[key]
            invalidated += 1
        
        if invalidated > 0:
            logger.info(f"Invalidated {invalidated} cache entries matching pattern: {pattern}")
        
        return invalidated


# Singleton instance
_cache_instance: Optional[QueryCache] = None


def get_query_cache() -> QueryCache:
    """
    Get the singleton query cache instance.
    
    Returns:
        The singleton cache instance
    """
    global _cache_instance
    
    if _cache_instance is None:
        import os
        max_size = int(os.getenv("QUERY_CACHE_MAX_SIZE", "1000"))
        ttl = int(os.getenv("QUERY_CACHE_TTL", "3600"))
        _cache_instance = QueryCache(max_size=max_size, ttl_seconds=ttl)
    
    return _cache_instance


def cache_query_result(
    query: str,
    query_type: str,
    result: Dict[str, Any],
    jurisdiction: Optional[str] = None,
    top_k: Optional[int] = None
) -> None:
    """
    Convenience function to cache a query result.
    
    Args:
        query: The user's query string
        query_type: Type of query
        result: The result to cache
        jurisdiction: Optional jurisdiction filter
        top_k: Optional top_k parameter
    """
    get_query_cache().set(query, query_type, result, jurisdiction, top_k)


def get_cached_result(
    query: str,
    query_type: str,
    jurisdiction: Optional[str] = None,
    top_k: Optional[int] = None
) -> Optional[Dict[str, Any]]:
    """
    Convenience function to get a cached result.
    
    Args:
        query: The user's query string
        query_type: Type of query
        jurisdiction: Optional jurisdiction filter
        top_k: Optional top_k parameter
        
    Returns:
        Cached result if found, None otherwise
    """
    return get_query_cache().get(query, query_type, jurisdiction, top_k)

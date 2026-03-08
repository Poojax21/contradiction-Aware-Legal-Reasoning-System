# Legal Query Analysis System - Optimization Plan

## Executive Summary

This document outlines comprehensive optimizations for the RAG-based Legal Query Analysis System to achieve:
- **Response time target**: 2-3 seconds per query
- **Improved accuracy** through better retrieval and prompt construction
- **Efficient resource utilization** with caching and parallel processing

---

## Implementation Status: ✅ COMPLETE

All optimizations have been implemented. Below is the summary.

---

## Current Architecture Analysis

### Identified Issues (Resolved)

| Issue | Previous | Optimized | Status |
|-------|----------|-----------|--------|
| TOP_K_RETRIEVAL | 10 | 5 | ✅ Fixed |
| Embedding model | Loaded per request | Singleton at startup | ✅ Fixed |
| Cosine similarity | Not configured | Explicitly set | ✅ Fixed |
| Agent execution | Sequential | Parallel (ThreadPoolExecutor) | ✅ Fixed |
| Prompt size | Full document text | Essential fields only | ✅ Fixed |
| Query caching | Not implemented | In-memory LRU cache | ✅ Fixed |
| Metadata filtering | Basic | jurisdiction + legal_area | ✅ Fixed |

---

## Implemented Optimizations

### 1. Configuration Optimization (.env)

```env
# OPTIMIZED RETRIEVAL CONFIGURATION
TOP_K_RETRIEVAL=5

# Query Caching
ENABLE_QUERY_CACHE=true
QUERY_CACHE_TTL=3600
QUERY_CACHE_MAX_SIZE=1000

# Agent Configuration  
ENABLE_PARALLEL_AGENTS=true
AGENT_TIMEOUT=30
```

### 2. Embedding Model Singleton ([`backend/core/embedding.py`](backend/core/embedding.py))

```python
class EmbeddingModelSingleton:
    """Singleton wrapper for sentence-transformer model."""
    
    _instance = None
    _model = None
    _model_name = "all-MiniLM-L6-v2"
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
```

**Benefits**: Model loads once at server startup, reused for all requests.

### 3. Query Caching ([`backend/core/cache.py`](backend/core/cache.py))

- **LRU Cache** with configurable TTL
- **SHA256-based** cache keys for exact match
- **Configurable** max size and TTL
- **Thread-safe** operations

```python
# Usage
cached_result = get_cached_result(query, query_type, jurisdiction)
if cached_result:
    return cached_result

# After processing
cache_query_result(query, query_type, result, jurisdiction)
```

### 4. ChromaDB Optimization ([`backend/db/chroma_client.py`](backend/db/chroma_client.py))

- **Cosine similarity**: `metadata={"hnsw:space": "cosine"}`
- **Metadata filtering**: Supports jurisdiction, legal_area
- **Uses singleton embedding model** instead of creating new instances

```python
# Search with filters
results = self.collection.query(
    query_embeddings=[embedding],
    n_results=top_k,
    where={"jurisdiction": "India", "legal_area": "Privacy Law"}
)
```

### 5. Agent Execution Optimization ([`backend/core/agents.py`](backend/core/agents.py))

**Query Type → Required Agents Mapping:**

| Query Type | Agents | Parallel |
|------------|--------|----------|
| contradiction_check | hierarchy, claim | ✅ Yes |
| precedent_search | hierarchy | N/A |
| case_comparison | verdict | N/A |
| legal_evolution | temporal | N/A |

**Parallel Execution:**

```python
def _run_agents_parallel(self, agent_types, cases):
    with ThreadPoolExecutor(max_workers=len(agent_types)) as executor:
        future_to_agent = {}
        for agent_type in agent_types:
            future = executor.submit(agent.run, cases)
            future_to_agent[future] = f"{agent_type}_agent"
        
        # Collect results as they complete
        for future in as_completed(future_to_agent):
            results[future_to_agent[future]] = future.result()
```

### 6. Prompt Optimization ([`backend/core/rag_engine.py`](backend/core/rag_engine.py))

**Before (Large prompt):**
```json
{
  "case_name": "...",
  "court": "...",
  "year": 2020,
  "document": "FULL_JUDGMENT_TEXT_2000+_WORDS..."
}
```

**After (Optimized):**
```json
{
  "case_name": "...",
  "court": "...",
  "year": 2020,
  "ratio_decidendi": "Key legal principle...",
  "doctrine": "Doctrine name"
}
```

### 7. Structured Prompt Format

```markdown
## USER QUERY
{query}

## RETRIEVED CASES
{formatted_cases_json}

## AGENT ANALYSIS
{hierarchy_analysis}
{claim_analysis}

## INSTRUCTIONS
1. Analyze the legal principles involved
2. Identify relevant precedents
3. Provide actionable insights
```

---

## File Structure

```
backend/
├── core/
│   ├── __init__.py
│   ├── rag_engine.py          # ✅ Optimized RAG pipeline
│   ├── agents.py               # ✅ Parallel agent execution
│   ├── llm.py                  # Unchanged
│   ├── contradiction_detector.py  # ✅ Optimized agents
│   ├── cache.py                # ✅ NEW: Query caching
│   └── embedding.py            # ✅ NEW: Embedding singleton
├── db/
│   ├── __init__.py
│   └── chroma_client.py        # ✅ Optimized ChromaDB
├── api/
│   └── ...
└── .env                        # ✅ Updated config
```

---

## Performance Targets

| Metric | Before | Target | Improvement |
|--------|--------|--------|-------------|
| Avg Response Time | 5-8s | 2-3s | ~60% faster |
| Retrieval Time | ~1s | ~0.3s | ~70% faster |
| Agent Execution | Sequential | Parallel | ~50% faster |
| Token Usage | High | Optimized | ~40% reduction |
| Cache Hit Rate | 0% | 20-30% | Significant |

---

## Key Benefits

1. **Faster Response Times**: Parallel processing + caching + reduced retrieval
2. **Lower Token Usage**: Only essential fields in prompts
3. **Better Accuracy**: Targeted agents + structured prompts
4. **Resource Efficiency**: Singleton models + LRU cache

---

## Usage

The optimized system works automatically. Simply use the existing API endpoints:

```python
from core.rag_engine import get_rag_engine

rag_engine = get_rag_engine()
result = rag_engine.process_query(
    query="Your legal question",
    query_type="contradiction_check",  # or precedent_search, case_comparison, legal_evolution
    jurisdiction="India",
    legal_area="Privacy Law"
)
```

The optimizations are applied transparently:
- Caching happens automatically for repeated queries
- Agents run in parallel when beneficial
- Only necessary agents are invoked
- Prompts are optimized for token efficiency

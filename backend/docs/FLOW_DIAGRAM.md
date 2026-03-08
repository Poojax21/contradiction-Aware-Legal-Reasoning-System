# EDI Legal Query System - Architecture Flow

## System Overview

The EDI (Electronic Digital Intelligence) Legal Query System uses a **Retrieval Augmented Generation (RAG)** pipeline to process legal queries. Below is the complete flow diagram and architecture explanation.

---

## Complete Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT REQUEST                                      │
│  POST /api/analyze                                                               │
│  { query: "...", query_type: "...", jurisdiction: "...", top_k: ... }           │
└─────────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         API ROUTE LAYER (query.py)                                │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │  validate_query()                                                            │ │
│  │  - Check query_type is valid                                                │ │
│  │  - Check jurisdiction is valid                                              │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         RAG ENGINE (rag_engine.py)                               │
│                                                                                  │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │  Step 1: ChromaDB Search (chroma_client.py)                              │   │
│  │  ┌─────────────────┐    ┌──────────────────┐    ┌────────────────────┐  │   │
│  │  │ Generate Embedding │──▶│ Semantic Search │──▶│ Retrieve Top-K    │  │   │
│  │  │ (sentence_transformers)  │ (ChromaDB)      │    │ Cases            │  │   │
│  │  └─────────────────┘    └──────────────────┘    └────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
│                                      │                                           │
│                                      ▼                                           │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │  Step 2: Route to Query-Type Specific Handler                           │   │
│  │                                                                           │   │
│  │  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌────────┐ │   │
│  │  │ contradiction_   │ │ precedent_      │ │ case_           │ │ legal_ │ │   │
│  │  │ check()         │ │ search()        │ │ comparison()    │ │ evol.  │ │   │
│  │  └────────┬────────┘ └────────┬────────┘ └────────┬────────┘ └───┬────┘ │   │
│  │           │                  │                  │              │       │   │
│  │           ▼                  ▼                  ▼              ▼       │   │
│  │  ┌────────────────────────────────────────────────────────────────────┐  │   │
│  │  │              AGENT ORCHESTRATION (agents.py)                      │  │   │
│  │  │                                                                     │  │   │
│  │  │  Query Type    →    Agents to Run    →    Purpose                  │  │   │
│  │  │  ─────────────────────────────────────────────────────────────      │  │   │
│  │  │  contradiction    [hierarchy, temporal, claim]  → Detect conflicts  │  │   │
│  │  │  precedent       [hierarchy, claim]           → Find authorities    │  │   │
│  │  │  comparison      [verdict, claim]             → Compare cases       │  │   │
│  │  │  evolution       [temporal]                   → Track changes      │  │   │
│  │  └────────────────────────────────────────────────────────────────────┘  │   │
│  │                                    │                                        │   │
│  │                                    ▼                                        │   │
│  │  ┌────────────────────────────────────────────────────────────────┐     │   │
│  │  │  Step 3: LLM Generation (llm.py)                                │     │   │
│  │  │                                                                   │     │   │
│  │  │  ┌─────────────────────┐    ┌─────────────────────────────────┐ │     │   │
│  │  │  │ Build Query-Specific │──▶│ Send to OpenRouter API         │ │     │   │
│  │  │  │ System Prompt        │    │ (meta-llama/llama-3-8b-instruct)│ │     │   │
│  │  │  └─────────────────────┘    └─────────────────────────────────┘ │     │   │
│  │  └────────────────────────────────────────────────────────────────┘     │   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
│                                      │                                           │
│                                      ▼                                           │
│  ┌──────────────────────────────────────────────────────────────────────────┐   │
│  │  Step 4: Build Response                                                   │   │
│  │  { query, query_type, cases_retrieved, processing_time, explanation... }│   │
│  └──────────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT RESPONSE                                     │
│  { query, query_type, cases_retrieved, processing_time, explanation, ... }     │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Query Type Processing Details

### 1. Contradiction Check (`query_type: "contradiction_check"`)
```
User Query
    │
    ▼
ChromaDB Search (Top-K cases)
    │
    ▼
┌─────────────────────────────────────────┐
│  ContradictionDetector                  │
│  ├── run_targeted_analysis()            │
│  │   ├── HierarchyAgent (court authority)│
│  │   ├── TemporalAgent (timeline)       │
│  │   └── ClaimAgent (legal principles)  │
│  └── detect_contradictions()             │
└────────────────────────────────────────┘
    │
    ▼
LLM with "Contradiction Expert" System Prompt
    │
    ▼
Response: Contradictions found, severity, explanation
```

### 2. Precedent Search (`query_type: "precedent_search"`)
```
User Query
    │
    ▼
ChromaDB Search (Top-K cases)
    │
    ▼
┌─────────────────────────────────────────┐
│  AgentOrchestrator                      │
│  └── run_targeted_analysis()            │
│      ├── HierarchyAgent (binding auth)  │
│      └── ClaimAgent (legal principles)  │
└─────────────────────────────────────────┘
    │
    ▼
LLM with "Precedent Expert" System Prompt
    │
    ▼
Response: Relevant precedents, court authority, binding status
```

### 3. Case Comparison (`query_type: "case_comparison"`)
```
User Query
    │
    ▼
ChromaDB Search (Top-K cases)
    │
    ▼
(No agents needed - direct LLM comparison)
    │
    ▼
LLM with "Case Comparison Expert" System Prompt
    │
    ▼
Response: Detailed comparison table, similarities, differences
```

### 4. Legal Evolution (`query_type: "legal_evolution"`)
```
User Query
    │
    ▼
ChromaDB Search (Top-K cases)
    │
    ▼
┌─────────────────────────────────────────┐
│  AgentOrchestrator                      │
│  └── run_targeted_analysis()            │
│      └── TemporalAgent (timeline)       │
└─────────────────────────────────────────┘
    │
    ▼
LLM with "Legal Historian" System Prompt
    │
    ▼
Response: Timeline analysis, evolution of principles, future trends
```

---

## Agent Descriptions

| Agent | Purpose | Used In |
|-------|---------|---------|
| **ClaimAgent** | Extracts legal claims and assertions from cases | contradiction, precedent |
| **EvidenceAgent** | Finds supporting arguments and evidence | All (full analysis) |
| **VerdictAgent** | Summarizes court verdicts | comparison |
| **HierarchyAgent** | Checks court level priority and binding authority | contradiction, precedent |
| **TemporalAgent** | Analyzes timeline changes in legal interpretation | contradiction, evolution |

---

## Performance Optimizations Applied

### 1. Targeted Agent Execution
Instead of running ALL 5 agents for every query, we now run only the relevant agents:
- **Before**: 5 agents + 1 LLM call = ~6 operations
- **After**: 1-3 agents + 1 LLM call = ~2-4 operations

### 2. Query-Type-Specific Prompts
Each query type now has a distinct system prompt and detailed prompt structure:
- Contradiction Check: Focus on conflicts and legal implications
- Precedent Search: Focus on binding authority and relevance
- Case Comparison: Focus on similarities and differences
- Legal Evolution: Focus on timeline and trends

### 3. Fixed Import Order
Moved `import json` to the top of rag_engine.py for proper module loading.

---

## RAG + LLM Verification

This system **DOES** use RAG followed by LLM:

1. **R (Retrieval)**: ChromaDB semantic search retrieves relevant cases based on query embedding
2. **A (Augmentation)**: Retrieved cases are formatted into the prompt as context
3. **G (Generation)**: LLM generates response using the augmented context

### Verification Points:
- ✅ ChromaDB search in [`chroma_client.py`](backend/db/chroma_client.py) - retrieves cases
- ✅ Embedding generation in [`chroma_client.py`](backend/db/chroma_client.py:85) - creates query embeddings  
- ✅ RAG Engine in [`rag_engine.py`](backend/core/rag_engine.py) - combines retrieval with LLM
- ✅ LLM calls in [`llm.py`](backend/core/llm.py) - generates final response

---

## Environment Variables

```
OPENROUTER_API_KEY=sk-or-v1-...    # API key for LLM
LLM_MODEL=meta-llama/llama-3-8b-instruct  # Model to use
TOP_K_RETRIEVAL=10                  # Number of cases to retrieve
CHROMA_PERSIST_DIR=./data/chroma    # ChromaDB storage location
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/analyze` | POST | Submit legal query for analysis |
| `/api/query-types` | GET | Get available query types |
| `/api/jurisdictions` | GET | Get available jurisdictions |

---

## Response Format

```json
{
  "query": "User's legal query",
  "query_type": "contradiction_check|precedent_search|case_comparison|legal_evolution",
  "jurisdiction": "India|US|UK|Global",
  "cases_retrieved": 10,
  "processing_time": 2.5,
  "retrieved_cases": [...],
  "explanation": "LLM generated analysis...",
  // Query-type specific fields:
  "contradictions": [...],      // For contradiction_check
  "precedents": [...],          // For precedent_search
  "comparison": "...",          // For case_comparison
  "timeline": [...]             // For legal_evolution
}
```

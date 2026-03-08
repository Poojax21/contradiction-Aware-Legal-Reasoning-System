"""
Query Analysis Router

Handles query analysis endpoint for the RAG pipeline.
"""

from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
import logging

from core.rag_engine import get_rag_engine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["query"])


# Request models
class QueryAnalysisRequest(BaseModel):
    query: str
    query_type: str = "contradiction_check"
    jurisdiction: Optional[str] = None
    top_k: Optional[int] = None


# Response models
class RetrievedCase(BaseModel):
    case_id: str
    case_name: str
    court: Optional[str] = None
    year: Optional[int] = None
    citation: Optional[str] = None
    score: float
    document: str
    metadata: dict


class Contradiction(BaseModel):
    type: str
    description: str
    cases_involved: list
    severity: str
    explanation: Optional[str] = None


class AgentLog(BaseModel):
    agent: str
    timestamp: str
    data: dict


class QueryAnalysisResponse(BaseModel):
    query: str
    query_type: str
    jurisdiction: Optional[str]
    cases_retrieved: int
    processing_time: float
    retrieved_cases: list
    # Contradiction check fields
    contradiction_verdict: Optional[str] = None
    conflicts_found: Optional[int] = 0
    all_relationships: Optional[list] = None
    conflicts: Optional[list] = None
    severity: Optional[str] = None
    analysis: Optional[str] = None
    recommendation: Optional[str] = None
    
    # New Extracted Legal Analytics
    doctrines_identified: Optional[list] = None
    extracted_principle: Optional[str] = None
    confidence_score: Optional[dict] = None
    reasoning_graph: Optional[list] = None
    
    # Other query type fields
    explanation: Optional[str] = None
    agent_logs: Optional[dict] = None
    # Precedent search fields
    total_precedents: Optional[int] = None
    precedent_list: Optional[list] = None
    binding_authority_count: Optional[int] = None
    persuasive_authority_count: Optional[int] = None
    primary_precedent: Optional[dict] = None
    # Case comparison fields
    comparison_table: Optional[list] = None
    similarities: Optional[list] = None
    differences: Optional[list] = None
    cases_compared: Optional[int] = None
    key_takeaways: Optional[str] = None
    # Legal evolution fields
    timeline: Optional[list] = None
    timeline_years: Optional[str] = None
    evolution_period: Optional[str] = None
    landmark_cases: Optional[list] = None
    major_doctrinal_changes: Optional[list] = None
    current_position: Optional[str] = None
    future_trend: Optional[str] = None


@router.post("/analyze", response_model=QueryAnalysisResponse)
async def analyze_query(request: QueryAnalysisRequest):
    """
    Analyze a legal query using the RAG pipeline.
    
    Args:
        request: QueryAnalysisRequest with query details
        
    Returns:
        QueryAnalysisResponse with analysis results
    """
    logger.info(f"Received query analysis request: {request.query[:50]}...")
    
    try:
        # Validate query type
        valid_types = [
            "contradiction_check",
            "precedent_search", 
            "case_comparison",
            "legal_evolution"
        ]
        
        if request.query_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid query_type. Must be one of: {valid_types}"
            )
        
        # Validate jurisdiction if provided
        valid_jurisdictions = ["India", "US", "UK", "Global"]
        
        if request.jurisdiction and request.jurisdiction not in valid_jurisdictions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid jurisdiction. Must be one of: {valid_jurisdictions}"
            )
        
        # Process query through RAG engine
        rag_engine = get_rag_engine()
        
        result = rag_engine.process_query(
            query=request.query,
            query_type=request.query_type,
            jurisdiction=request.jurisdiction,
            top_k=request.top_k
        )
        
        logger.info(f"Query analysis complete. Cases retrieved: {result.get('cases_retrieved', 0)}")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


@router.get("/query-types")
async def get_query_types():
    """Get available query types."""
    return {
        "query_types": [
            {
                "id": "contradiction_check",
                "name": "Contradiction Check",
                "description": "Detect contradictions between court judgments"
            },
            {
                "id": "precedent_search",
                "name": "Precedent Search",
                "description": "Find relevant legal precedents"
            },
            {
                "id": "case_comparison",
                "name": "Case Comparison",
                "description": "Compare multiple cases"
            },
            {
                "id": "legal_evolution",
                "name": "Legal Evolution",
                "description": "Analyze how legal interpretation has changed over time"
            }
        ]
    }


@router.get("/jurisdictions")
async def get_jurisdictions():
    """Get available jurisdictions."""
    return {
        "jurisdictions": [
            {"id": "India", "name": "India"},
            {"id": "US", "name": "United States"},
            {"id": "UK", "name": "United Kingdom"},
            {"id": "Global", "name": "Global"}
        ]
    }

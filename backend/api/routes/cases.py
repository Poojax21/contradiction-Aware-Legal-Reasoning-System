"""
Cases Router

Handles case database operations.
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Query
import logging
import uuid

from db.chroma_client import get_chroma_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["cases"])


# Request models
class CaseCreate(BaseModel):
    case_name: str
    citation: str
    court: str
    year: int
    judges: List[str]
    facts: str
    ratio_decidendi: str
    judgment_text: str
    doctrine: str
    jurisdiction: str


# Response models
class CaseResponse(BaseModel):
    case_id: str
    case_name: str
    citation: Optional[str] = None
    court: Optional[str] = None
    year: Optional[int] = None
    judges: Optional[List[str]] = None
    facts: Optional[str] = None
    ratio_decidendi: Optional[str] = None
    judgment_text: Optional[str] = None
    doctrine: Optional[str] = None
    jurisdiction: Optional[str] = None


class GraphNode(BaseModel):
    id: str
    case_name: str
    court: str
    year: int


class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


@router.get("/cases", response_model=List[CaseResponse])
async def get_cases(
    search: Optional[str] = Query(None, description="Search cases"),
    court: Optional[str] = Query(None, description="Filter by court"),
    year: Optional[int] = Query(None, description="Filter by year"),
    jurisdiction: Optional[str] = Query(None, description="Filter by jurisdiction"),
    limit: int = Query(50, description="Maximum cases to return")
):
    """
    Get list of legal cases with optional filters.
    
    Args:
        search: Search query for case name
        court: Filter by court name
        year: Filter by year
        jurisdiction: Filter by jurisdiction
        limit: Maximum number of cases to return
        
    Returns:
        List of cases
    """
    logger.info(f"Getting cases (search: {search}, court: {court}, year: {year})")
    
    try:
        chroma_client = get_chroma_client()
        
        # Get all cases
        cases = chroma_client.get_all_cases(limit=limit)
        
        # Ensure judges is a list to satisfy Pydantic and frontend requirements
        for c in cases:
            if 'judges' in c and isinstance(c['judges'], str):
                c['judges'] = [j.strip() for j in c['judges'].split(',') if j.strip()]
        
        # Apply filters
        if search:
            cases = [c for c in cases if search.lower() in c.get('case_name', '').lower()]
        
        if court:
            cases = [c for c in cases if c.get('court') == court]
        
        if year:
            cases = [c for c in cases if c.get('year') == year]
        
        if jurisdiction:
            cases = [c for c in cases if c.get('jurisdiction') == jurisdiction]
        
        return cases
        
    except Exception as e:
        logger.error(f"Error getting cases: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving cases: {str(e)}"
        )


@router.post("/cases", response_model=CaseResponse)
async def create_case(case_data: CaseCreate):
    """
    Add a new legal case to the database.
    
    Args:
        case_data: Case information
        
    Returns:
        Created case
    """
    logger.info(f"Creating case: {case_data.case_name}")
    
    try:
        chroma_client = get_chroma_client()
        
        # Generate case ID
        case_id = f"case_{uuid.uuid4().hex[:8]}"
        
        # Prepare case data
        case = {
            "case_id": case_id,
            "case_name": case_data.case_name,
            "citation": case_data.citation,
            "court": case_data.court,
            "year": case_data.year,
            "judges": case_data.judges,
            "facts": case_data.facts,
            "ratio_decidendi": case_data.ratio_decidendi,
            "judgment_text": case_data.judgment_text,
            "doctrine": case_data.doctrine,
            "jurisdiction": case_data.jurisdiction
        }
        
        # Create text for embedding
        text_to_embed = f"""
        {case_data.case_name}
        Citation: {case_data.citation}
        Court: {case_data.court}, Year: {case_data.year}
        Judges: {', '.join(case_data.judges)}
        Facts: {case_data.facts}
        Ratio Decidendi: {case_data.ratio_decidendi}
        Doctrine: {case_data.doctrine}
        {case_data.judgment_text}
        """
        
        # Add to ChromaDB
        chroma_client.add_case(
            case_id=case_id,
            case_data=case,
            text_to_embed=text_to_embed
        )
        
        logger.info(f"Case created: {case_id}")
        
        return CaseResponse(
            case_id=case_id,
            case_name=case_data.case_name,
            citation=case_data.citation,
            court=case_data.court,
            year=case_data.year,
            judges=case_data.judges,
            facts=case_data.facts,
            ratio_decidendi=case_data.ratio_decidendi,
            judgment_text=case_data.judgment_text,
            doctrine=case_data.doctrine,
            jurisdiction=case_data.jurisdiction
        )
        
    except Exception as e:
        logger.error(f"Error creating case: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error creating case: {str(e)}"
        )


@router.get("/cases/{case_id}", response_model=CaseResponse)
async def get_case(case_id: str):
    """
    Get a specific case by ID.
    
    Args:
        case_id: Case identifier
        
    Returns:
        Case details
    """
    logger.info(f"Getting case: {case_id}")
    
    try:
        chroma_client = get_chroma_client()
        case = chroma_client.get_case(case_id)
        
        if not case:
            raise HTTPException(
                status_code=404,
                detail=f"Case not found: {case_id}"
            )
            
        # Ensure judges is a list for the frontend
        if 'judges' in case and isinstance(case['judges'], str):
            case['judges'] = [j.strip() for j in case['judges'].split(',') if j.strip()]
        
        return case
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting case: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving case: {str(e)}"
        )


@router.get("/graph", response_model=GraphResponse)
async def get_contradiction_graph():
    """
    Get contradiction graph data for visualization.
    
    Returns:
        Graph with nodes and edges
    """
    logger.info("Getting contradiction graph data")
    
    try:
        chroma_client = get_chroma_client()
        cases = chroma_client.get_all_cases(limit=100)
        
        # Create nodes
        nodes = []
        for case in cases:
            nodes.append(GraphNode(
                id=case.get('case_id', ''),
                case_name=case.get('case_name', 'Unknown'),
                court=case.get('court', 'Unknown'),
                year=case.get('year', 2000)
            ))
        
        # Create edges (improved mock relationships)
        edges = []
        
        if len(cases) >= 2:
            relationships = ['contradiction', 'citation', 'support']
            
            # Connect cases in a more interesting way than a single chain
            for i in range(len(cases)):
                case_id = cases[i].get('case_id', '')
                
                # Each case connects to 1-2 other cases probabilistically
                # Connect to previous cases (citations/precedents)
                if i > 0:
                    target_idx = (i - 1)
                    edges.append(GraphEdge(
                        source=case_id,
                        target=cases[target_idx].get('case_id', ''),
                        relationship=relationships[i % len(relationships)]
                    ))
                
                # Occasional cross-connections
                if i > 3:
                    target_idx = (i - 3) % len(cases)
                    if target_idx != i:
                        edges.append(GraphEdge(
                            source=case_id,
                            target=cases[target_idx].get('case_id', ''),
                            relationship=relationships[(i+1) % len(relationships)]
                        ))
                
                # Connect Supreme Court cases to many others as "support" (binding)
                if cases[i].get('court') == 'Supreme Court':
                    for j in range(min(3, len(cases))):
                        if i != j:
                             edges.append(GraphEdge(
                                source=cases[j].get('case_id', ''),
                                target=case_id,
                                relationship='support'
                            ))

        # Remove duplicate edges
        seen_edges = set()
        unique_edges = []
        for edge in edges:
            edge_key = tuple(sorted([edge.source, edge.target]))
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                unique_edges.append(edge)

        return GraphResponse(nodes=nodes, edges=unique_edges)
        
    except Exception as e:
        logger.error(f"Error getting graph: {e}")
        # Return empty graph
        return GraphResponse(nodes=[], edges=[])


@router.post("/seed/load")
async def load_seed_data():
    """
    Load landmark cases into ChromaDB.
    
    Returns:
        Number of cases loaded
    """
    logger.info("Loading seed data into ChromaDB")
    
    try:
        chroma_client = get_chroma_client()
        count = chroma_client.reload_seed_data()
        
        return {
            "success": True,
            "cases_loaded": count,
            "message": f"Loaded {count} landmark cases into ChromaDB"
        }
        
    except Exception as e:
        logger.error(f"Error loading seed data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error loading seed data: {str(e)}"
        )

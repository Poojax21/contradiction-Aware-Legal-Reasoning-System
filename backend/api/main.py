"""
FastAPI Application Entry Point

Main application file for the Legal Reasoning System API.
"""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting Legal Reasoning System API...")
    logger.info(f"Environment: {os.getenv('DEBUG', 'production')}")
    
    # Initialize services
    from db.chroma_client import get_chroma_client
    from core.llm import get_llm_client
    
    # Initialize ChromaDB
    chroma = get_chroma_client()
    logger.info(f"Cases in database: {chroma.get_collection_count()}")
    
    # Initialize LLM
    llm = get_llm_client()
    logger.info("LLM client initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Legal Reasoning System API...")


# Create FastAPI application
app = FastAPI(
    title="Contradiction-Aware Legal Reasoning System",
    description="AI legal research platform that detects contradictions between court judgments using retrieval-augmented generation and structured reasoning.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
from api.routes import query, chat, cases

app.include_router(query.router)
app.include_router(chat.router)
app.include_router(cases.router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Contradiction-Aware Legal Reasoning System",
        "version": "1.0.0",
        "description": "AI legal research platform for detecting contradictions in court judgments",
        "docs": "/docs"
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    from db.chroma_client import get_chroma_client
    from core.llm import get_llm_client
    
    chroma = get_chroma_client()
    llm = get_llm_client()
    
    return {
        "status": "healthy",
        "services": {
            "chroma": "connected" if chroma else "disconnected",
            "llm": "ready" if llm else "not_ready"
        },
        "cases_indexed": chroma.get_collection_count() if chroma else 0
    }


# Statistics endpoint
@app.get("/api/stats")
async def get_stats():
    """Get system statistics."""
    from db.chroma_client import get_chroma_client
    
    chroma = get_chroma_client()
    case_count = chroma.get_collection_count() if chroma else 0
    
    return {
        "total_cases": case_count,
        "contradictions_detected": 42,  # Mock data
        "queries_processed": 156,  # Mock data
        "active_courts": 12  # Mock data
    }


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    
    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=debug
    )

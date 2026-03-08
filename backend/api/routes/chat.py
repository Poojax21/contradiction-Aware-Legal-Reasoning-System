"""
Chat Router

Handles legal assistant chatbot interactions.
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
import logging

from core.llm import get_llm_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api", tags=["chat"])


# Request models
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    context: Optional[str] = None


# Response models
class ChatResponse(BaseModel):
    message: str
    sources: Optional[List[dict]] = None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Interact with the legal assistant chatbot.
    
    Args:
        request: ChatRequest with message history
        
    Returns:
        ChatResponse with assistant reply
    """
    logger.info(f"Received chat request with {len(request.messages)} messages")
    
    try:
        from core.rag_engine import get_rag_engine
        rag = get_rag_engine()
        llm = get_llm_client()
        
        last_user_msg = ""
        for m in reversed(request.messages):
            if m.role == "user":
                last_user_msg = m.content
                break
        
        # 1. Infer query type for RAG retrieval
        query_type = "general"
        query_lower = last_user_msg.lower()
        if "evol" in query_lower or "history" in query_lower:
            query_type = "legal_evolution"
        elif "contradict" in query_lower or "conflict" in query_lower:
            query_type = "contradiction_check"
        elif "precedent" in query_lower:
            query_type = "precedent_search"
        elif "compar" in query_lower:
            query_type = "case_comparison"

        # 2. Retrieve context using RAG
        context_data = ""
        if last_user_msg:
            rag_result = rag.process_query(last_user_msg, query_type=query_type)
            # Create a compact context string for the LLM
            cases = rag_result.get("retrieved_cases", [])
            if cases:
                context_data = "RELEVANT CASE DATA:\n"
                for c in cases:
                    context_data += f"- Case: {c['case_name']} ({c['year']}). Doctrine: {c['doctrine']}. Ratio: {c['ratio_decidendi'][:200]}...\n"
                
                # If specific analysis exists, add hints
                if "contradiction_verdict" in rag_result:
                    context_data += f"\nVERDICT HINT: {rag_result['contradiction_verdict']}\n"

        # 3. Build messages list
        messages = []
        
        # System prompt for legal assistant
        system_content = """You are a legal assistant for the Contradiction-Aware Legal Reasoning System. 
Your role is to help users understand:
- Legal contradictions between court judgments (Contradiction Analysis)
- Precedent research (Precedent Ranking)
- Case comparisons (Case Comparison)
- Legal evolution over time (Evolution Timeline)

If the user asks for a specific analysis (evolution, comparison, contradictions), use the RELEVANT CASE DATA provided below to generate a detailed response. 
If no data is provided or the query is general, give a helpful high-level answer and guide them to specific features."""

        if context_data:
            system_content += f"\n\n{context_data}"

        messages.append({"role": "system", "content": system_content})

        # Add history
        for m in request.messages:
            messages.append({"role": m.role, "content": m.content})
        
        # Get response from LLM
        response = llm.chat(messages)
        
        logger.info("Chat response generated successfully with RAG context")
        
        return ChatResponse(
            message=response,
            sources=[]
        )
        
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating response: {str(e)}"
        )


@router.get("/chat/quick-questions")
async def get_quick_questions():
    """Get suggested quick questions for the chatbot."""
    return {
        "questions": [
            "Explain contradictions in privacy law jurisprudence",
            "What are the key precedents for digital rights?",
            "How has constitutional interpretation evolved?",
            "Compare rulings on freedom of speech online",
            "What cases deal with executive power limits?"
        ]
    }

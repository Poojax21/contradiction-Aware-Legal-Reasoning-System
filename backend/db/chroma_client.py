"""
ChromaDB Client Module - Optimized Version

This module handles vector storage and retrieval using ChromaDB.
Optimizations include:
- Singleton embedding model (loaded once)
- Cosine similarity for semantic search
- Metadata filtering (jurisdiction, legal_area)
- Efficient batch processing

Features:
- Uses the global embedding singleton for consistent embeddings
- Configures ChromaDB for cosine similarity search
- Supports metadata filtering for precise retrieval
- Optimized for performance with reduced embeddings
"""

import os
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChromaDBClient:
    """Optimized client for ChromaDB vector operations."""
    
    def __init__(self):
        self.persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        self.collection_name = "legal_cases"
        
        # Use the singleton embedding model instead of creating new instance
        from core.embedding import get_embedding_model
        self.embedding_model = get_embedding_model()
        logger.info("Using global embedding model singleton")
        
        # Initialize ChromaDB client
        try:
            import chromadb
            from chromadb.config import Settings
            
            self.client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            logger.info(f"ChromaDB client initialized at {self.persist_dir}")
            
        except ImportError:
            logger.warning("ChromaDB not installed. Using in-memory mock.")
            self.client = None
        except Exception as e:
            logger.warning(f"Could not initialize ChromaDB: {e}. Using mock mode.")
            self.client = None
        
        # Create or get collection with cosine similarity
        self.collection = None
        if self.client:
            try:
                self.collection = self.client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={
                        "description": "Legal cases for contradiction detection",
                        "hnsw:space": "cosine"  # Use cosine similarity
                    }
                )
                logger.info(f"Collection '{self.collection_name}' ready with cosine similarity")
            except Exception as e:
                logger.error(f"Error creating collection: {e}")
        
        # In-memory storage for mock mode
        self.mock_cases = {}
        self.mock_embeddings = {}
        
        # Auto-load seed data if collection is empty
        self._ensure_seed_data_loaded()
    
    def _ensure_seed_data_loaded(self):
        """Load seed data into ChromaDB if collection is empty."""
        if not self.collection:
            logger.warning("No ChromaDB collection - using mock mode")
            if not self.mock_cases:
                self._load_seed_data()
            return
        
        try:
            count = self.collection.count()
            if count == 0:
                logger.info("Loading seed data into ChromaDB...")
                self._load_seed_data()
            else:
                logger.info(f"ChromaDB already has {count} cases")
        except Exception as e:
            logger.error(f"Error checking collection: {e}")
    
    def _load_seed_data(self):
        """Load real landmark cases from seed_data.py into ChromaDB."""
        try:
            from data.seed_data import SAMPLE_CASES
            
            for case in SAMPLE_CASES:
                case_id = case.get('case_id', case.get('case_name', '').lower().replace(' ', '_'))
                
                # Prepare metadata
                metadata = {
                    'case_name': case.get('case_name', ''),
                    'citation': case.get('citation', ''),
                    'court': case.get('court', ''),
                    'year': case.get('year', 0),
                    'jurisdiction': case.get('jurisdiction', ''),
                    'legal_area': case.get('legal_area', ''),
                    'doctrine': case.get('doctrine', ''),
                    'ratio_decidendi': case.get('ratio_decidendi', ''),
                    'facts': case.get('facts', ''),
                    'holding': case.get('holding', ''),
                    'judges': ','.join(case.get('judges', []))
                }
                
                # Create text for embedding
                text_to_embed = f"""
                {case.get('case_name', '')}
                Citation: {case.get('citation', '')}
                Court: {case.get('court', '')}, Year: {case.get('year', '')}
                Facts: {case.get('facts', '')}
                Ratio Decidendi: {case.get('ratio_decidendi', '')}
                Doctrine: {case.get('doctrine', '')}
                Holding: {case.get('holding', '')}
                """
                
                if self.collection:
                    self.collection.add(
                        ids=[case_id],
                        documents=[text_to_embed],
                        metadatas=[metadata]
                    )
                else:
                    # In mock mode, add straight to mock dict
                    metadata['case_id'] = case_id
                    metadata['document'] = text_to_embed
                    self.mock_cases[case_id] = metadata
            
            logger.info(f"Loaded {len(SAMPLE_CASES)} landmark cases into Database")
            
        except Exception as e:
            logger.error(f"Error loading seed data: {e}")
    
    def get_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using the singleton embedding model.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
            Embedding vector
        """
        return self.embedding_model.encode(text)
    
    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        return self.embedding_model.encode_batch(texts)
    
    def add_case(
        self,
        case_id: str,
        case_data: Dict[str, Any],
        text_to_embed: str
    ) -> bool:
        """
        Add a legal case to the vector store.
        
        Args:
            case_id: Unique case identifier
            case_data: Case metadata
            text_to_embed: Text content for embedding
            
        Returns:
            Success status
        """
        try:
            embedding = self.get_embedding(text_to_embed)
            
            if self.collection:
                self.collection.add(
                    ids=[case_id],
                    embeddings=[embedding],
                    documents=[text_to_embed],
                    metadatas=[case_data]
                )
                logger.info(f"Case {case_id} added to ChromaDB")
            else:
                # Mock mode
                self.mock_cases[case_id] = case_data
                self.mock_embeddings[case_id] = embedding
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding case: {e}")
            # Fallback to mock
            self.mock_cases[case_id] = case_data
            return True
    
    def search_cases(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search for similar cases using semantic search with cosine similarity.
        
        Optimizations:
        - Reduced default top_k from 10 to 5
        - Uses cosine similarity (configured at collection level)
        - Supports metadata filtering for jurisdiction, legal_area
        
        Args:
            query: Search query
            top_k: Number of results to return (default 5)
            filters: Optional metadata filters (jurisdiction, legal_area)
            include_distances: Include similarity scores
            
        Returns:
            List of similar cases with scores
        """
        # Enforce maximum top_k for performance
        top_k = min(top_k, 10)
        
        try:
            query_embedding = self.get_embedding(query)
            
            if self.collection:
                # Build filter conditions
                where_clause = None
                if filters:
                    # Support filtering by jurisdiction and legal_area
                    where_clause = {}
                    if "jurisdiction" in filters:
                        where_clause["jurisdiction"] = filters["jurisdiction"]
                    if "legal_area" in filters:
                        where_clause["legal_area"] = filters["legal_area"]
                
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where=where_clause,
                    include=["documents", "metadatas", "distances"] if include_distances else ["documents", "metadatas"]
                )
                
                cases = []
                if results["ids"] and len(results["ids"]) > 0:
                    for i, case_id in enumerate(results["ids"][0]):
                        metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                        
                        # Calculate similarity score (1 - distance for cosine)
                        similarity = 1.0
                        if include_distances and results["distances"]:
                            similarity = 1 - results["distances"][0][i]
                        
                        case = {
                            "case_id": case_id,
                            "score": similarity,
                            "document": results["documents"][0][i],
                            "metadata": metadata,
                            # Flatten key fields for compatibility
                            "case_name": metadata.get('case_name', ''),
                            "court": metadata.get('court', ''),
                            "year": metadata.get('year', 0),
                            "jurisdiction": metadata.get('jurisdiction', ''),
                            "legal_area": metadata.get('legal_area', ''),
                            "doctrine": metadata.get('doctrine', ''),
                            # Include ratio_decidendi for prompt optimization
                            "ratio_decidendi": metadata.get('ratio_decidendi', '')
                        }
                        cases.append(case)
                
                return cases
            else:
                # Mock search
                return self._mock_search(query, top_k, filters)
                
        except Exception as e:
            logger.error(f"Search error: {e}")
            return self._mock_search(query, top_k, filters)
    
    def search_with_rerank(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        rerank_top: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Search with optional reranking step.
        
        First retrieves more cases than needed, then reranks based on
        keyword overlap and semantic similarity.
        
        Args:
            query: Search query
            top_k: Number of final results
            filters: Optional metadata filters
            rerank_top: Number of cases to retrieve before reranking
            
        Returns:
            List of reranked cases
        """
        # Retrieve more candidates for reranking
        candidates = self.search_cases(
            query=query,
            top_k=rerank_top * 2,  # Get more candidates
            filters=filters
        )
        
        if len(candidates) <= top_k:
            return candidates
        
        # Simple reranking by keyword overlap
        query_terms = set(query.lower().split())
        scored_cases = []
        
        for case in candidates:
            # Score by keyword overlap in case_name and legal_area
            case_text = f"{case.get('case_name', '')} {case.get('legal_area', '')} {case.get('doctrine', '')}".lower()
            case_terms = set(case_text.split())
            overlap = len(query_terms & case_terms)
            
            # Combined score: semantic similarity + keyword overlap
            combined_score = (case.get('score', 0) * 0.7) + (overlap * 0.1)
            case['combined_score'] = combined_score
            scored_cases.append(case)
        
        # Sort by combined score and return top_k
        scored_cases.sort(key=lambda x: x.get('combined_score', 0), reverse=True)
        return scored_cases[:top_k]
    
    def _mock_search(self, query: str, top_k: int, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Smart mock search: phrase matching + jurisdiction awareness + topic extraction."""
        query_lower = query.lower()
        
        from data.seed_data import SAMPLE_CASES
        
        # ── Step 1: Extract legal topic and expand keywords ──────────
        TOPIC_KEYWORDS = {
            "internet_shutdown": [
                "internet shutdown", "telecom suspension", "network restriction",
                "communication blackout", "4g restriction", "internet access",
                "digital speech", "online speech", "internet ban",
                "network shutdown", "internet speed", "digital access",
            ],
            "surveillance": [
                "surveillance", "government surveillance", "police surveillance",
                "telephone tapping", "phone tapping", "wiretapping",
                "domiciliary visits", "secret picketing", "monitoring",
                "digital surveillance", "cell phone tracking",
            ],
            "privacy": [
                "privacy", "right to privacy", "personal liberty",
                "data protection", "bodily integrity", "aadhaar",
                "information privacy", "confidentiality",
            ],
            "free_speech": [
                "freedom of speech", "free speech", "freedom of expression",
                "censorship", "hate speech", "press freedom",
                "media freedom", "speech restriction", "Article 19",
            ],
            "due_process": [
                "due process", "fair trial", "natural justice",
                "bail", "detention", "habeas corpus",
            ],
        }

        # Find matching topics and collect expanded keywords
        matched_phrases = []
        for topic, phrases in TOPIC_KEYWORDS.items():
            for phrase in phrases:
                if phrase in query_lower:
                    matched_phrases.append(phrase)
                    # Add all sibling phrases from this topic as expanded keywords
                    matched_phrases.extend(phrases)
        matched_phrases = list(set(matched_phrases))

        # ── Step 2: Infer preferred jurisdiction from query ──────────
        preferred_jurisdiction = None
        if filters and "jurisdiction" in filters:
            preferred_jurisdiction = filters["jurisdiction"]
        else:
            jurisdiction_hints = {
                "India": ["indian court", "indian law", "india", "article 21",
                          "article 19", "supreme court of india", "high court of"],
                "United States": ["us court", "american law", "united states",
                                  "first amendment", "fourth amendment", "scotus"],
                "United Kingdom": ["uk court", "british law", "united kingdom",
                                   "house of lords", "uksc"],
            }
            for jur, hints in jurisdiction_hints.items():
                if any(h in query_lower for h in hints):
                    preferred_jurisdiction = jur
                    break

        # ── Step 3: Score each case ──────────────────────────────────
        scored_cases = []
        query_words = set(query_lower.split())
        # Remove stop words for single-word matching
        stop_words = {"do", "have", "the", "a", "an", "is", "are", "on",
                      "in", "of", "and", "or", "between", "with", "has",
                      "that", "this", "for", "to", "from", "by", "at",
                      "its", "it", "be", "was", "were", "been", "can",
                      "could", "would", "should", "will", "may", "might"}
        meaningful_words = query_words - stop_words

        for case in SAMPLE_CASES:
            score = 0.0

            # Build case text from all relevant fields
            case_text = " ".join([
                case.get('case_name', ''),
                case.get('legal_area', ''),
                case.get('doctrine', ''),
                case.get('facts', ''),
                case.get('ratio_decidendi', ''),
                case.get('holding', ''),
                " ".join(case.get('keywords', [])),
                " ".join(case.get('constitutional_articles', [])),
            ]).lower()

            # ── Phrase matching (highest weight: +5 per phrase) ───
            for phrase in matched_phrases:
                if phrase in case_text:
                    score += 5.0

            # ── Bigram matching from query (+3 per bigram) ───
            words_list = query_lower.split()
            for i in range(len(words_list) - 1):
                bigram = f"{words_list[i]} {words_list[i+1]}"
                if bigram in stop_words:
                    continue
                if bigram in case_text:
                    score += 3.0

            # ── Single word matching (+1 per meaningful word) ───
            for word in meaningful_words:
                if word in case_text:
                    score += 1.0

            # ── Keyword metadata matching (+4 per keyword hit) ───
            case_keywords = [kw.lower() for kw in case.get('keywords', [])]
            for kw in case_keywords:
                if kw in query_lower:
                    score += 4.0

            # ── Doctrine matching (+3) ───
            doctrine_lower = case.get('doctrine', '').lower()
            for word in meaningful_words:
                if word in doctrine_lower:
                    score += 3.0

            # ── Legal area matching (+2) ───
            legal_area = case.get('legal_area', '').lower()
            for word in meaningful_words:
                if word in legal_area:
                    score += 2.0

            # ── Jurisdiction scoring ───
            case_jurisdiction = case.get('jurisdiction', '')
            if preferred_jurisdiction:
                if case_jurisdiction == preferred_jurisdiction:
                    score += 3.0      # Boost matching jurisdiction
                else:
                    score *= 0.3      # Heavy penalty for wrong jurisdiction

            # ── Hard jurisdiction filter ───
            if filters and "jurisdiction" in filters:
                if case_jurisdiction != filters["jurisdiction"]:
                    score = 0.0

            if score > 0:
                scored_cases.append((case, score))

        # ── Step 4: Sort and apply relevance threshold ───────────────
        scored_cases.sort(key=lambda x: x[1], reverse=True)

        # Only include cases above a minimum relevance threshold
        if scored_cases:
            max_score = scored_cases[0][1]
            threshold = max_score * 0.15  # Must be at least 15% of best match
            scored_cases = [(c, s) for c, s in scored_cases if s >= threshold]

        # ── Step 5: Format results ───────────────────────────────────
        results = []
        for case, score in scored_cases[:top_k]:
            # Normalize score to 0-1 range
            norm_score = min(score / 50.0, 1.0)
            results.append({
                "case_id": case.get('case_id', ''),
                "case_name": case.get('case_name', ''),
                "court": case.get('court', ''),
                "year": case.get('year', 0),
                "jurisdiction": case.get('jurisdiction', ''),
                "legal_area": case.get('legal_area', ''),
                "doctrine": case.get('doctrine', ''),
                "ratio_decidendi": case.get('ratio_decidendi', ''),
                "citation": case.get('citation', ''),
                "score": norm_score,
                "document": f"{case.get('facts', '')} {case.get('ratio_decidendi', '')}",
                "metadata": {
                    "court": case.get('court', ''),
                    "year": case.get('year', 0),
                    "jurisdiction": case.get('jurisdiction', ''),
                    "legal_area": case.get('legal_area', ''),
                    "doctrine": case.get('doctrine', ''),
                    "ratio_decidendi": case.get('ratio_decidendi', ''),
                    "citation": case.get('citation', ''),
                    "case_name": case.get('case_name', ''),
                }
            })
        
        return results
    
    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific case by ID."""
        if self.collection:
            try:
                result = self.collection.get(ids=[case_id], include=["documents", "metadatas"])
                if result["ids"] and len(result["ids"]) > 0:
                    return {
                        "case_id": case_id,
                        "document": result["documents"][0],
                        "metadata": result["metadatas"][0]
                    }
            except Exception as e:
                logger.error(f"Error getting case: {e}")
        
        return self.mock_cases.get(case_id)
    
    def get_all_cases(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all cases from the database."""
        if self.collection:
            try:
                result = self.collection.get(limit=limit, include=["metadatas", "documents"])
                cases = []
                for i, case_id in enumerate(result["ids"]):
                    case_data = dict(result["metadatas"][i]) if result["metadatas"] else {}
                    case_data["case_id"] = case_id
                    if result.get("documents") and len(result["documents"]) > i:
                        case_data["judgment_text"] = result["documents"][i]
                    cases.append(case_data)
                return cases[:limit]
            except Exception as e:
                logger.error(f"Error getting all cases: {e}")
        
        all_cases = list(self.mock_cases.values())
        return all_cases[:limit]
    
    def delete_case(self, case_id: str) -> bool:
        """Delete a case from the database."""
        try:
            if self.collection:
                self.collection.delete(ids=[case_id])
            if case_id in self.mock_cases:
                del self.mock_cases[case_id]
            return True
        except Exception as e:
            logger.error(f"Error deleting case: {e}")
            return False
    
    def get_collection_count(self) -> int:
        """Get the number of cases in the collection."""
        if self.collection:
            try:
                return self.collection.count()
            except:
                pass
        return len(self.mock_cases)
    
    def reload_seed_data(self) -> int:
        """Reload seed data into ChromaDB. Returns number of cases loaded."""
        if not self.collection:
            logger.warning("No ChromaDB collection available")
            return 0
        
        try:
            # Clear existing collection
            try:
                self.client.delete_collection(name=self.collection_name)
            except:
                pass
            
            # Recreate collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={
                    "description": "Legal cases for contradiction detection",
                    "hnsw:space": "cosine"
                }
            )
            
            # Load seed data
            self._load_seed_data()
            
            return self.collection.count()
            
        except Exception as e:
            logger.error(f"Error reloading seed data: {e}")
            return 0


# Singleton instance
chroma_client = ChromaDBClient()


def get_chroma_client() -> ChromaDBClient:
    """Get the singleton ChromaDB client instance."""
    return chroma_client

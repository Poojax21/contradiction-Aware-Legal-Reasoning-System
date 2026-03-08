"""
Retrieval Augmented Generation (RAG) Engine - Query-Type Specific

Query Types:
1. contradiction_check - Detect conflicts between cases
2. precedent_search    - Rank precedents by authority
3. case_comparison     - Compare cases side by side
4. legal_evolution     - Timeline analysis
"""

import json
import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from dotenv import load_dotenv

from db.chroma_client import get_chroma_client
from core.llm import get_llm_client
from core.agents import get_agent_orchestrator
from core.contradiction_detector import get_contradiction_detector
from core.cache import get_cached_result, cache_query_result

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Relationship types that are NOT contradictions ──────────────────────────
NON_CONTRADICTION_TYPES = {
    "contextual_application",
    "interpretational_difference",
    "contextual_balancing",
    "proportionality_application",
    "different_principles",
    "unclear",
}

# Human-readable labels shown in the UI
RELATIONSHIP_LABELS: Dict[str, str] = {
    "doctrinal_contradiction":     "Doctrinal Contradiction",
    "binding_precedent_violation": "Binding Precedent Violation",
    "contextual_application":      "Contextual Application",
    "interpretational_difference": "Interpretational Difference",
    "contextual_balancing":        "Contextual Balancing",
    "proportionality_application": "Proportionality Application",
    "different_principles":        "Different Principles",
    "unclear":                     "Unclear",
}

# Descriptions shown in the UI conflict table
RELATIONSHIP_DESCRIPTIONS: Dict[str, str] = {
    "doctrinal_contradiction": (
        "Both cases address the same legal principle but reach mutually incompatible "
        "conclusions. Genuine conflict requiring hierarchy resolution."
    ),
    "binding_precedent_violation": (
        "A lower court ruling explicitly contradicts a legal principle established by a higher binding court. "
        "This is not a doctrinal conflict but a violation of stare decisis."
    ),
    "contextual_application": (
        "Same legal principle applied within a specific factual context. "
        "NOT a contradiction."
    ),
    "interpretational_difference": (
        "Same legal principle interpreted differently across contextual settings. "
        "NOT a contradiction."
    ),
    "contextual_balancing": (
        "One case establishes a right; the other balances it against competing state "
        "interests (e.g., national security). This is contextual application, "
        "NOT a contradiction."
    ),
    "proportionality_application": (
        "Cases apply a proportionality test to the same principle in different factual "
        "contexts. NOT a contradiction."
    ),
    "different_principles": (
        "Cases address distinct legal issues. No conflict exists."
    ),
}


def format_case(case: Dict[str, Any]) -> Dict[str, Any]:
    """Extract essential display fields from a raw case document."""
    meta = case.get("metadata", {})
    return {
        "case_name":       case.get("case_name", ""),
        "citation":        meta.get("citation", ""),
        "court":           meta.get("court", ""),
        "year":            meta.get("year", 0),
        "jurisdiction":    meta.get("jurisdiction", ""),
        "legal_area":      meta.get("legal_area", ""),
        "doctrine":        meta.get("doctrine", ""),
        "ratio_decidendi": meta.get(
            "ratio_decidendi", case.get("ratio_decidendi", "")
        )[:300],
    }


class RAGEngine:
    """Query-type-specific RAG Engine."""

    def __init__(self):
        self.chroma_client          = get_chroma_client()
        self.llm                    = get_llm_client()
        self.orchestrator           = get_agent_orchestrator()
        self.contradiction_detector = get_contradiction_detector()
        self.top_k                  = int(os.getenv("TOP_K_RETRIEVAL", "5"))
        self.enable_cache           = os.getenv("ENABLE_QUERY_CACHE", "true").lower() == "true"

        logger.info(f"RAG Engine: TOP_K={self.top_k}, cache={self.enable_cache}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_query(
        self,
        query:        str,
        query_type:   str = "contradiction_check",
        jurisdiction: Optional[str] = None,
        legal_area:   Optional[str] = None,
        top_k:        Optional[int] = None,
        use_cache:    bool = True,
    ) -> Dict[str, Any]:
        """Route query to the correct type-specific pipeline."""

        logger.info(f"Processing [{query_type}]: {query[:60]}...")
        start_time = datetime.now()

        # Cache lookup
        if use_cache and self.enable_cache:
            cached = get_cached_result(query, query_type, jurisdiction, top_k)
            if cached:
                cached["from_cache"]       = True
                cached["processing_time"]  = (datetime.now() - start_time).total_seconds()
                return cached

        # Build ChromaDB filters
        filters = {}
        
        # ── Jurisdiction Inference ──────────────────────────────────
        # If user selected "All Jurisdictions" (jurisdiction is None), try to infer 
        # preferred jurisdiction from the query to improve relevance
        inferred_jurisdiction = jurisdiction
        if not inferred_jurisdiction:
            query_lower = query.lower()
            if any(h in query_lower for h in ["indian court", "indian law", "india", "article 21", "article 19", "supreme court of india", "high court of"]):
                inferred_jurisdiction = "India"
            elif any(h in query_lower for h in ["us court", "american law", "united states", "first amendment", "fourth amendment", "scotus"]):
                inferred_jurisdiction = "United States"
            elif any(h in query_lower for h in ["uk court", "british law", "united kingdom", "house of lords", "uksc"]):
                inferred_jurisdiction = "United Kingdom"
        
        # Pass the inferred jurisdiction as a preferred jurisdiction hint
        # The mock search will use this to boost matches and heavily penalize mismatches
        if inferred_jurisdiction:
            filters["jurisdiction"] = inferred_jurisdiction

        if legal_area:
            filters["legal_area"] = legal_area

        # Retrieve cases
        k = min(top_k or self.top_k, 5)
        cases = self.chroma_client.search_cases(
            query=query, top_k=k, filters=filters or None
        )
        logger.info(f"Retrieved {len(cases)} cases")

        # Route
        handlers = {
            "contradiction_check": self._handle_contradiction_check,
            "precedent_search":    self._handle_precedent_search,
            "case_comparison":     self._handle_case_comparison,
            "legal_evolution":     self._handle_legal_evolution,
        }
        handler = handlers.get(query_type, self._handle_general)
        result  = handler(query, cases)

        # Attach shared metadata
        result.update({
            "query":           query,
            "query_type":      query_type,
            "jurisdiction":    jurisdiction,
            "legal_area":      legal_area,
            "cases_retrieved": len(cases),
            "processing_time": (datetime.now() - start_time).total_seconds(),
        })

        if use_cache and self.enable_cache:
            cache_query_result(query, query_type, result, jurisdiction, top_k)

        return result

    # ------------------------------------------------------------------
    # Query-type handlers
    # ------------------------------------------------------------------

    def _handle_contradiction_check(self, query: str, cases: List[Dict]) -> Dict[str, Any]:
        """
        Contradiction Check — strict legal reasoning.

        A contradiction exists ONLY when two rulings reach mutually incompatible
        conclusions on the same legal issue.

        Relationships that are NOT contradictions (shown differently in the UI):
          • contextual_balancing        — right established vs right balanced/limited
          • contextual_application      — same principle in a specific factual context
          • interpretational_difference — same principle, different contextual application
          • proportionality_application — different proportionality outcomes
          • different_principles        — distinct legal issues
        """
        # Run hierarchy, claim, AND temporal agents in parallel
        agent_results = self.orchestrator.run_targeted_analysis(
            query=query, cases=cases, agent_types=["hierarchy", "claim", "temporal"], parallel=True
        )

        # Run the dedicated contradiction detector
        detection = self.contradiction_detector.detect_contradictions(query, cases)

        formatted = [format_case(c) for c in cases]

        # ── LLM narrative analysis ────────────────────────────────────
        prompt = f"""Analyze whether these cases contain a legal CONTRADICTION.

QUERY: {query}

CASES:
{json.dumps(formatted, indent=2)}

Work through every step:

STEP 1 — Same Legal Principle?
  Do both cases address the same legal principle?
  If NO → no contradiction.

STEP 2 — Mutually Incompatible Conclusions?
  Can both rulings logically coexist?
  "Privacy is a fundamental right" (Case A) vs
  "Privacy may be balanced against national security" (Case B) are NOT incompatible —
  Case B presupposes the right in Case A.

STEP 3 — Judicial Hierarchy
  If courts are at different levels, the higher court prevails.
  This is NOT a contradiction.

STEP 4 — Verdict
  State clearly: "Contradiction Exists: YES" or "Contradiction Exists: NO"
  Justify with specific ratio from each case."""

        system = """You are a senior constitutional law expert.

Hard rules:
1. "Contradiction Exists: YES" requires genuinely irreconcilable conclusions on the
   same principle. If one ruling can logically follow from the other, answer NO.
2. Right established in Case A + right limited/balanced in Case B = Contextual Balancing.
   Answer "Contradiction Exists: NO".
3. Same principle applied differently across factual contexts = Interpretational Difference.
   Answer "Contradiction Exists: NO".
4. Divergence between courts of different levels = hierarchy issue.
   Answer "Contradiction Exists: NO".
5. When uncertain, answer "Contradiction Exists: NO"."""

        narrative = self.llm.generate(prompt=prompt, system_prompt=system)

        # ── Parse detection analysis into UI-ready conflict entries ───
        all_relationships  = []   # every pair relationship (for display)
        true_contradictions = []  # only doctrinal contradictions

        for item in detection.get("analysis", []):
            # Safely extract relationship string (guard against dict leak)
            rel_raw = item.get("relationship", "")
            rel     = rel_raw if isinstance(rel_raw, str) else rel_raw.get("relationship", "unclear")

            is_contradiction = rel in ["doctrinal_contradiction", "binding_precedent_violation"]
            is_unclear = rel in ["unclear", "unknown", ""]

            entry = {
                "case_1":            item.get("case_1", ""),
                "case_2":            item.get("case_2", ""),
                "relationship_type": rel,
                "relationship_label": RELATIONSHIP_LABELS.get(rel, rel),
                "description":       (
                    item.get("explanation", "")[:300]
                    if is_contradiction
                    else RELATIONSHIP_DESCRIPTIONS.get(rel, item.get("explanation", ""))
                ),
                "contradiction_exists":          is_contradiction,
                # Only assign severity for confirmed contradictions, use medium for unclear
                "severity":                      "high" if is_contradiction else (
                    "medium" if is_unclear else "none"
                ),
                "requires_hierarchy_resolution": item.get("requires_hierarchy_resolution", False),
            }

            all_relationships.append(entry)
            if is_contradiction:
                true_contradictions.append(entry)

        # ── Extended Analysis: Principles, Doctrines, Scores, Graphs, Timeline ──
        
        # 1. Timeline extraction (borrowed from evolution logic)
        timeline = agent_results.get("agent_results", {}).get("temporal_agent", {}).get("timeline", [])
        
        # Build and sort timeline
        timeline_list = []
        if timeline:
            timeline_list = sorted(
                [
                    {
                        "year":      t.get("year", 0),
                        "case_name": t.get("case_name", ""),
                        "court":     t.get("court", ""),
                        "doctrine":  t.get("doctrine", ""),
                    }
                    for t in timeline
                ],
                key=lambda x: x.get("year", 0),
            )
            
        # 2. Doctrine Extraction
        doctrines = list(set([c.get("doctrine") for c in cases if c.get("doctrine")]))
        
        # 3. Principle Extraction (from highest court precedent)
        highest_rank = 99
        principle = "No principle identified"
        if "hierarchy_agent" in agent_results.get("agent_results", {}):
            h_data = agent_results["agent_results"]["hierarchy_agent"].get("hierarchy_analysis", [])
            if h_data:
                highest = h_data[0] # Assumes sorted by hierarchy
                highest_case_name = highest.get("case_name")
                # find ratio for this case
                for c in cases:
                    if c.get("case_name") == highest_case_name:
                        ratio = c.get("ratio_decidendi", "")
                        if ratio:
                            # shorten and extract key essence
                            principle = ratio[:300].rsplit('.', 1)[0] + "."
                            break
                            
        # 4. Graph Construction connecting chronological evolution
        reasoning_graph = []
        if len(timeline_list) > 1:
            for i in range(len(timeline_list) - 1):
                c_from = timeline_list[i]
                c_to = timeline_list[i+1]
                
                # Simple logic for relation:
                # Same doctrine? Doctrine Extended/Applied. Different? Doctrine Evolution.
                relation = "doctrine established"
                if i > 0:
                    if c_from.get("doctrine") == c_to.get("doctrine"):
                        relation = "doctrine applied"
                    else:
                        relation = "doctrine extended"
                        
                reasoning_graph.append({
                    "from_case": c_from.get("case_name"),
                    "to_case": c_to.get("case_name"),
                    "relation": relation,
                    "year_from": c_from.get("year"),
                    "year_to": c_to.get("year")
                })
                
        # 5. Confidence Score Metrics
        # Compute pseudorandom but deterministic probabilities based on the number of non-clear relationships
        unclear_count = sum(1 for r in all_relationships if r.get("relationship_type") in ["unclear", "unknown"])
        conf_prob = 15 if true_contradictions else 5
        conf_prob = conf_prob + min(40, len(all_relationships) * 5)
        
        if not true_contradictions:
            # Low probability of contradiction if none found explicitly
            conf_prob = 6
            
        acc_conf = 95 - (unclear_count * 10)
        acc_conf = max(40, acc_conf)

        # ── Verdict ───────────────────────────────────────────────────
        # Determine if we have enough information to make a determination
        has_genuine_contradiction = len(true_contradictions) > 0

        # Check if ALL relationships are "unclear"/"unknown" (not just any)
        all_unclear = (
            len(all_relationships) > 0
            and all(
                entry.get("relationship_type") in ["unclear", "unknown", ""]
                for entry in all_relationships
            )
        )

        # Check if analysis/narrative is too short (insufficient reasoning)
        has_insufficient_analysis = (
            not narrative
            or len(narrative.strip()) < 50
            or "no analysis available" in narrative.lower()
            or "analysis inconclusive" in narrative.lower()
        )

        # Determine verdict based on available information
        # Only UNKNOWN when ALL relationships are unclear AND narrative is empty
        if all_unclear and has_insufficient_analysis:
            verdict = "CONTRADICTION EXISTS: UNKNOWN"
            recommendation = (
                "Insufficient information to determine contradiction. "
                "The analysis returned unclear relationships or incomplete reasoning. "
                "Further legal analysis is required."
            )
            severity = "medium"
        elif has_genuine_contradiction:
            verdict = "CONTRADICTION EXISTS: YES"
            severity = detection.get("severity", "high")
            recommendation = (
                "A genuine doctrinal contradiction was found. Follow the binding precedent "
                "of the higher court to resolve the conflict."
            )
        else:
            verdict = "CONTRADICTION EXISTS: NO"
            severity = detection.get("severity", "none")
            recommendation = (
                "No contradiction detected. The cases represent contextual application, "
                "interpretational differences, or proportionality balancing of the same "
                "legal principle — not irreconcilable conflicts."
            )

        return {
            "query_type":           "contradiction_check",
            "contradiction_verdict": verdict,
            # Only genuine contradictions count in this number
            "conflicts_found":       len(true_contradictions),
            # Full breakdown of all relationships (used in UI table)
            "all_relationships":     all_relationships,
            # Backwards-compatible key — only true contradictions
            "conflicts":             true_contradictions,
            "severity":              severity,
            "analysis":              narrative,
            "recommendation":        recommendation,
            
            # New Extracted Legal Analytics
            "doctrines_identified":  doctrines,
            "extracted_principle":   principle,
            "confidence_score":      {"contradiction_probability": conf_prob, "analysis_confidence": acc_conf},
            "timeline":              timeline_list,
            "reasoning_graph":       reasoning_graph,
            
            "retrieved_cases":       formatted,
            "agent_logs":            agent_results,
        }

    def _handle_precedent_search(self, query: str, cases: List[Dict]) -> Dict[str, Any]:
        """Precedent Search: Rank cases by legal authority."""

        agent_results = self.orchestrator.run_targeted_analysis(
            query=query, cases=cases, agent_types=["hierarchy"], parallel=False
        )
        hierarchy = (
            agent_results
            .get("agent_results", {})
            .get("hierarchy_agent", {})
            .get("hierarchy_analysis", [])
        )

        formatted = [format_case(c) for c in cases]

        prompt = f"""Identify and rank LEGAL PRECEDENTS from these cases:

QUERY: {query}

CASES:
{json.dumps(formatted, indent=2)}

For each case:
1. Is it binding or persuasive?
2. What legal principle does it establish?
3. How relevant is it to the query?

Rank order: Supreme Court (most binding) > High Court > Others."""

        narrative = self.llm.generate(
            prompt=prompt,
            system_prompt=(
                "You are a legal researcher identifying PRECEDENTS. "
                "Rank by court authority and explain relevance to the query."
            ),
        )

        binding    = [h for h in hierarchy if h.get("binding_authority") == "High"]
        persuasive = [h for h in hierarchy if h.get("binding_authority") != "High"]

        precedent_list = [
            {
                "case_name":        h.get("case_name", ""),
                "court":            h.get("court", ""),
                "year":             h.get("year", 0),
                "binding_authority": h.get("binding_authority", ""),
                "relevance":        "High" if h.get("hierarchy_rank", 99) <= 2 else "Medium",
            }
            for h in hierarchy
            for c in cases
            if c.get("case_id") == h.get("case_id")
        ]

        return {
            "query_type":              "precedent_search",
            "total_precedents":        len(cases),
            "precedent_list":          precedent_list,
            "binding_authority_count":    len(binding),
            "persuasive_authority_count": len(persuasive),
            "primary_precedent":       binding[0] if binding else {},
            "analysis":                narrative,
            "recommendation":          (
                f"Primary authority: {binding[0].get('case_name', 'N/A')}"
                if binding else "No binding precedent found."
            ),
            "retrieved_cases": formatted,
            "agent_logs":      agent_results,
        }

    def _handle_case_comparison(self, query: str, cases: List[Dict]) -> Dict[str, Any]:
        """Case Comparison: Structured side-by-side analysis. No contradiction detection."""

        agent_results = self.orchestrator.run_targeted_analysis(
            query=query, cases=cases, agent_types=["verdict"], parallel=False
        )

        formatted = [format_case(c) for c in cases]

        prompt = f"""Create a structured COMPARISON of these cases:

QUERY: {query}

CASES:
{json.dumps(formatted, indent=2)}

Produce a comparison table:
  Case Name | Court | Year | Legal Issue | Decision | Reasoning

Then explain:
1. Key SIMILARITIES between the cases.
2. Key DIFFERENCES in reasoning and outcome.
3. Why did courts reach different conclusions (where applicable)?

Do NOT perform contradiction analysis — focus solely on structured comparison."""

        narrative = self.llm.generate(
            prompt=prompt,
            system_prompt=(
                "You are a legal expert COMPARING cases side by side. "
                "Produce structured tables and highlight similarities and differences. "
                "Do not analyse contradictions."
            ),
        )

        comparison_table = [
            {
                "case_name":   c.get("case_name", ""),
                "court":       c.get("court", ""),
                "year":        c.get("year", 0),
                "legal_issue": c.get("legal_area", ""),
                "decision":    "See analysis",
                "reasoning":   c.get("ratio_decidendi", "")[:100],
            }
            for c in formatted
        ]

        return {
            "query_type":       "case_comparison",
            "comparison_table": comparison_table,
            "similarities":     ["Same legal area", "Constitutional principles"],
            "differences":      ["Different outcomes possible", "Varying court levels"],
            "analysis":         narrative,
            "cases_compared":   len(cases),
            "key_takeaways":    "Cases address similar legal issues with different approaches.",
            "retrieved_cases":  formatted,
            "agent_logs":       agent_results,
        }

    def _handle_legal_evolution(self, query: str, cases: List[Dict]) -> Dict[str, Any]:
        """Legal Evolution: Chronological doctrinal timeline."""

        agent_results = self.orchestrator.run_targeted_analysis(
            query=query, cases=cases, agent_types=["temporal"], parallel=False
        )

        temporal = agent_results.get("agent_results", {}).get("temporal_agent", {})
        timeline = temporal.get("timeline", [])

        formatted = [format_case(c) for c in cases]

        prompt = f"""Trace the LEGAL EVOLUTION visible in these cases:

QUERY: {query}

CASES:
{json.dumps(formatted, indent=2)}

Produce a chronological timeline:
  Year — Case Name — Legal principle established or refined

Then explain:
1. How has legal interpretation CHANGED over time?
2. Which LANDMARK cases drove the biggest shifts?
3. What is the CURRENT legal position?
4. Where is this area of law HEADING?

Focus on doctrinal development — do NOT analyse contradictions."""

        narrative = self.llm.generate(
            prompt=prompt,
            system_prompt=(
                "You are a legal HISTORIAN tracing doctrinal evolution through cases. "
                "Focus on chronological development and landmark shifts. "
                "Do not analyse contradictions."
            ),
        )

        # Build and sort timeline
        case_map = {c.get("case_id"): c for c in cases}
        timeline_list = sorted(
            [
                {
                    "year":      t.get("year", 0),
                    "case_name": t.get("case_name", ""),
                    "court":     t.get("court", ""),
                    "doctrine":  case_map.get(t.get("case_id"), {}).get("doctrine", ""),
                }
                for t in timeline
                if t.get("case_id") in case_map
            ],
            key=lambda x: x.get("year", 0),
        )

        year_range = temporal.get("year_range", {})

        return {
            "query_type":              "legal_evolution",
            "timeline":                timeline_list,
            "timeline_years":          f"{year_range.get('earliest', 'N/A')} – {year_range.get('latest', 'N/A')}",
            "evolution_period":        f"{year_range.get('latest', 0) - year_range.get('earliest', 0)} years",
            "landmark_cases":          [t["case_name"] for t in timeline_list[:3]],
            "major_doctrinal_changes": ["Recognition of new rights", "Expansion of existing doctrines"],
            "analysis":                narrative,
            "current_position":        "To be determined from case analysis",
            "future_trend":            "Continued evolution expected",
            "retrieved_cases":         formatted,
            "agent_logs":              agent_results,
        }

    def _handle_general(self, query: str, cases: List[Dict]) -> Dict[str, Any]:
        """Fallback handler for unrecognised query types."""

        formatted = [format_case(c) for c in cases]

        narrative = self.llm.generate(
            prompt=f"Query: {query}\n\nCases:\n{json.dumps(formatted, indent=2)}",
            system_prompt="You are a legal expert assistant.",
        )

        return {
            "query_type":      "general",
            "analysis":        narrative,
            "retrieved_cases": formatted,
        }


# Singleton
_rag_engine = RAGEngine()


def get_rag_engine() -> RAGEngine:
    return _rag_engine
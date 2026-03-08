"""
Contradiction Detection Module - Legal Reasoning Optimized

Contradiction exists ONLY when:
  (a) Both cases address the SAME legal principle, AND
  (b) They reach MUTUALLY INCOMPATIBLE conclusions on similar facts, AND
  (c) The difference cannot be explained by context, hierarchy, or balancing.

Never a contradiction:
  - Case A establishes a right; Case B limits/balances it  → contextual_balancing
  - Same principle applied in different factual settings   → contextual_application
  - Different proportionality outcomes                     → proportionality_application
  - Higher court vs lower court divergence                 → hierarchy resolution
"""

import logging
from typing import List, Dict, Any
from datetime import datetime
from core.llm import get_llm_client
from core.agents import get_agent_orchestrator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

VALID_RELATIONSHIP_TYPES = {
    "doctrinal_contradiction",
    "contextual_application",
    "interpretational_difference",
    "contextual_balancing",
    "proportionality_application",
    "different_principles",
    "binding_precedent_violation",
}

# Words in LLM output that strongly indicate balancing/context.
# Used as a safety net to downgrade false doctrinal_contradiction labels.
BALANCING_SIGNALS = (
    "balanc",
    "proportionalit",
    "state interest",
    "national security",
    "limitation",
    "restrict",
    "reasonable restriction",
    "contextual",
)


class ContradictionDetector:
    """Detects contradictions using strict legal reasoning."""

    def __init__(self):
        self.llm = get_llm_client()
        self.orchestrator = get_agent_orchestrator()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect_contradictions(self, query: str, cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze all case pairs and return a structured contradiction report.

        'contradictions_found' counts ONLY genuine doctrinal contradictions.
        Contextual balancing and interpretational differences are excluded.
        """
        logger.info(f"Analyzing {len(cases)} cases for legal contradictions...")

        agent_results = self.orchestrator.run_targeted_analysis(
            query=query, cases=cases, agent_types=["hierarchy"], parallel=False
        )
        hierarchy = (
            agent_results
            .get("agent_results", {})
            .get("hierarchy_agent", {})
            .get("hierarchy_analysis", [])
        )

        analysis = self._analyze_contradictions(cases, hierarchy)
        genuine  = [a for a in analysis if a["relationship"] == "doctrinal_contradiction"]

        return {
            "query":                 query,
            "timestamp":             datetime.now().isoformat(),
            "total_cases":           len(cases),
            "contradictions_found":  len(genuine),   # genuine contradictions only
            "analysis":              analysis,
            "severity":              self._calculate_severity(analysis),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _analyze_contradictions(
        self, cases: List[Dict], hierarchy: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Compare every case pair and classify their legal relationship."""

        analysis = []
        for i in range(len(cases)):
            for j in range(i + 1, len(cases)):
                c1, c2 = cases[i], cases[j]
                m1, m2 = c1.get("metadata", {}), c2.get("metadata", {})

                info1 = {
                    "case_name": c1.get("case_name", ""),
                    "court":     m1.get("court", ""),
                    "year":      m1.get("year", 0),
                    "doctrine":  m1.get("doctrine", ""),
                    "ratio":     m1.get("ratio_decidendi", c1.get("ratio_decidendi", ""))[:250],
                    "rank":      next((h["hierarchy_rank"] for h in hierarchy if h["case_name"] == c1.get("case_name")), 99),
                }
                info2 = {
                    "case_name": c2.get("case_name", ""),
                    "court":     m2.get("court", ""),
                    "year":      m2.get("year", 0),
                    "doctrine":  m2.get("doctrine", ""),
                    "ratio":     m2.get("ratio_decidendi", c2.get("ratio_decidendi", ""))[:250],
                    "rank":      next((h["hierarchy_rank"] for h in hierarchy if h["case_name"] == c2.get("case_name")), 99),
                }

                rel = self._determine_relationship(info1, info2)

                # Precedent Hierarchy Override
                if rel["relationship"] == "doctrinal_contradiction" or rel["relationship"] == "interpretational_difference":
                    # If courts are of different ranks, it's a hierarchy violation not just a contradiction
                    if info1["rank"] != info2["rank"]:
                        higher_court, lower_court = (info1, info2) if info1["rank"] < info2["rank"] else (info2, info1)
                        if higher_court["year"] <= lower_court["year"]:
                            rel["relationship"] = "binding_precedent_violation"
                            rel["explanation"] = f"The {lower_court['court']} ({lower_court['year']}) contradicts the binding precedent established by the {higher_court['court']} ({higher_court['year']}). The constitutional framework of the higher court prevails."

                analysis.append({
                    "case_1":                        c1.get("case_name", ""),
                    "case_2":                        c2.get("case_name", ""),
                    # Always a plain string — never a dict
                    "relationship":                  rel["relationship"],
                    "explanation":                   rel["explanation"],
                    "requires_hierarchy_resolution": rel["requires_hierarchy_resolution"],
                    # Explicit boolean for downstream consumers
                    "contradiction_exists":          rel["relationship"] in ["doctrinal_contradiction", "binding_precedent_violation"],
                })

        return analysis

    def _determine_relationship(self, case1: Dict, case2: Dict) -> Dict[str, Any]:
        """
        Ask the LLM to classify the legal relationship between two cases.
        Returns dict: { relationship, explanation, requires_hierarchy_resolution }
        
        First tries structured JSON output, falls back to text parsing.
        """
        # Try structured JSON output first
        json_prompt = f"""Compare these two court judgments and classify their legal relationship.

CASE 1: {case1['case_name']} ({case1['year']})
Court:    {case1['court']}
Doctrine: {case1['doctrine']}
Ratio:    {case1['ratio']}

CASE 2: {case2['case_name']} ({case2['year']})
Court:    {case2['court']}
Doctrine: {case2['doctrine']}
Ratio:    {case2['ratio']}

Classify the relationship as exactly ONE of:
- doctrinal_contradiction (same principle, irreconcilable conclusions)
- contextual_application (same principle in specific factual context)
- interpretational_difference (same principle, different application)
- contextual_balancing (right established vs right balanced/limited)
- proportionality_application (different proportionality outcomes)
- different_principles (distinct legal issues)
- unclear (insufficient information)

Respond ONLY with valid JSON:
{{"relationship": "<type>", "explanation": "<1-2 sentences>", "hierarchy_needed": true/false}}"""

        json_system = """You are a senior constitutional law expert.
Return ONLY valid JSON. No extra text.
If insufficient information, use "unclear" as relationship.
Hard rules:
1. Right established + right limited = contextual_balancing (NOT contradiction)
2. Different factual contexts = contextual_application (NOT contradiction)
3. Different court levels = hierarchy resolution (NOT contradiction)
4. Only "doctrinal_contradiction" when rulings are truly irreconcilable."""

        try:
            # Try JSON first
            json_result = self.llm.generate_structured(
                prompt=json_prompt,
                system_prompt=json_system,
                schema={
                    "relationship": {"type": "string"},
                    "explanation": {"type": "string"},
                    "hierarchy_needed": {"type": "boolean"}
                }
            )
            
            if json_result and "relationship" in json_result:
                rel = json_result.get("relationship", "unclear")
                # Validate relationship type
                if rel not in VALID_RELATIONSHIP_TYPES and rel not in ["unclear", "unknown"]:
                    rel = "unclear"
                
                return {
                    "relationship": rel,
                    "explanation": json_result.get("explanation", "Analysis from structured output."),
                    "requires_hierarchy_resolution": json_result.get("hierarchy_needed", False),
                }
        except Exception as e:
            logger.warning(f"JSON parsing failed, falling back to text: {e}")
        
        # Fallback to text-based parsing
        prompt = f"""Classify the legal relationship between these two court judgments.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CASE 1: {case1['case_name']} ({case1['year']})
Court:    {case1['court']}
Doctrine: {case1['doctrine']}
Ratio:    {case1['ratio']}

CASE 2: {case2['case_name']} ({case2['year']})
Court:    {case2['court']}
Doctrine: {case2['doctrine']}
Ratio:    {case2['ratio']}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Work through every step before choosing a relationship type:

STEP 1 — Same Legal Principle?
  Do both cases address the SAME legal principle or right?
  If NO → use "different_principles" and stop.

STEP 2 — Mutually Incompatible Conclusions?
  Ask: can both rulings logically coexist?
  Example that is NOT a contradiction:
    Case A — "Privacy is a fundamental right."
    Case B — "Privacy may be limited for national security."
  Case B presupposes the right from Case A; they coexist.
  Use "doctrinal_contradiction" ONLY when accepting one ruling
  forces you to completely reject the other.

STEP 3 — Judicial Hierarchy
  Cases from different court levels → higher court prevails.
  This is hierarchy resolution, NOT a contradiction.

STEP 4 — Pick exactly one type:
  "doctrinal_contradiction"     — same principle, genuinely irreconcilable conclusions
  "contextual_application"      — same principle applied in a specific factual context
  "interpretational_difference" — same principle, different contextual applications
  "contextual_balancing"        — right in Case A balanced against state interests in Case B
  "proportionality_application" — different proportionality outcomes, same principle
  "different_principles"        — cases address distinct legal issues

Reply in this exact format only (no extra text):
RELATIONSHIP: <type>
EXPLANATION: <one or two sentences>
HIERARCHY_RESOLUTION_NEEDED: <yes|no>"""

        system = """You are a senior constitutional law expert classifying relationships
between court judgments. Apply the following hard rules without exception:

RULE 1 — "doctrinal_contradiction" requires genuinely irreconcilable conclusions.
  If one ruling can logically follow from or coexist with the other, it is NOT
  a doctrinal contradiction.

RULE 2 — Right established in Case A + right limited/balanced in Case B
  = "contextual_balancing". NEVER "doctrinal_contradiction".

RULE 3 — Proportionality applied differently across factual contexts
  = "proportionality_application". NEVER "doctrinal_contradiction".

RULE 4 — Higher court vs lower court divergence = hierarchy resolution.
  NEVER "doctrinal_contradiction".

RULE 5 — When genuinely uncertain, prefer "interpretational_difference"
  over "doctrinal_contradiction".

RULE 6 — When insufficient information, use "unclear".

The most common false positive: "privacy is a fundamental right" (Case A) vs
"digital privacy must be balanced with national security" (Case B).
These are NOT contradictory — Case B applies a balancing test to the right
established in Case A. Classify as "contextual_balancing"."""

        try:
            raw = self.llm.generate(prompt=prompt, system_prompt=system)
            return self._parse_relationship_response(raw)
        except Exception as e:
            logger.error(f"Relationship analysis error: {e}")
            return {
                "relationship":                  "unclear",
                "explanation":                   "Analysis inconclusive due to an internal error.",
                "requires_hierarchy_resolution": False,
            }

    def _parse_relationship_response(self, raw: str) -> Dict[str, Any]:
        """
        Parse the structured LLM response into a relationship dict.

        Expected format:
          RELATIONSHIP: <type>
          EXPLANATION: <text>
          HIERARCHY_RESOLUTION_NEEDED: yes/no

        Falls back to body-text scanning if structured lines are absent.
        Includes a safety-net downgrade from doctrinal_contradiction to
        contextual_balancing when balancing signals appear in the response.
        """
        relationship = "unclear"
        explanation  = raw[:300]
        req_hier     = False

        for line in raw.splitlines():
            stripped    = line.strip()
            lower_strip = stripped.lower()

            if lower_strip.startswith("relationship:"):
                val = stripped.split(":", 1)[1].strip().lower().replace(" ", "_")
                if val in VALID_RELATIONSHIP_TYPES:
                    relationship = val

            elif lower_strip.startswith("explanation:"):
                explanation = stripped.split(":", 1)[1].strip()

            elif lower_strip.startswith("hierarchy_resolution_needed:"):
                req_hier = "yes" in lower_strip

        # Fallback: scan full body text if structured parsing found nothing
        if relationship == "unclear":
            raw_lower = raw.lower()
            for vtype in VALID_RELATIONSHIP_TYPES:
                if vtype in raw_lower or vtype.replace("_", " ") in raw_lower:
                    relationship = vtype
                    break

        # ── Safety net ────────────────────────────────────────────────────────
        # Guard against the most common LLM false-positive: classifying a
        # right-establishment + balancing-test pair as a doctrinal contradiction.
        # If balancing/contextual language appears alongside doctrinal_contradiction,
        # downgrade to contextual_balancing.
        if relationship == "doctrinal_contradiction":
            raw_lower = raw.lower()
            if any(signal in raw_lower for signal in BALANCING_SIGNALS):
                relationship = "contextual_balancing"
                explanation  = (
                    "Apparent tension resolved by contextual balancing: one case "
                    "establishes the right while the other applies limitations or "
                    "balances it against state interests. This is NOT a doctrinal "
                    "contradiction."
                )
                req_hier = False

        return {
            "relationship":                  relationship,
            "explanation":                   explanation,
            "requires_hierarchy_resolution": req_hier,
        }

    def _calculate_severity(self, analysis: List[Dict]) -> str:
        """Severity is based solely on confirmed doctrinal contradictions or binding precedent violations."""
        n = sum(1 for a in analysis if a.get("relationship") in ["doctrinal_contradiction", "binding_precedent_violation"])
        if n == 0:  return "none"
        if n == 1:  return "low"
        if n == 2:  return "medium"
        return "high"


# Singleton
_contradiction_detector = ContradictionDetector()


def get_contradiction_detector() -> ContradictionDetector:
    return _contradiction_detector
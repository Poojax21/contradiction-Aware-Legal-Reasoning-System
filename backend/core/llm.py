"""
OpenRouter LLM Integration Module

This module handles communication with OpenRouter API for LLM access.
Uses free models available on OpenRouter.
"""

import os
import json
import logging
import requests
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMClient:
    """Client for interacting with OpenRouter API."""
    
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.model = os.getenv("LLM_MODEL", "meta-llama/llama-3-8b-instruct")
        self.base_url = "https://openrouter.ai/api/v1"
        self.max_tokens = int(os.getenv("MAX_TOKENS", "2000"))
        
        if not self.api_key or self.api_key == "your_openrouter_key_here":
            logger.warning("OpenRouter API key not configured. Using mock responses.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate text using OpenRouter API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text response
        """
        # Use mock response immediately if no API key
        if self.mock_mode:
            return self._generate_mock_response(prompt, system_prompt)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://legal-reasoning-system.local",
            "X-Title": "Contradiction-Aware Legal Reasoning System"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens or self.max_tokens
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenRouter API error: {e}")
            return self._generate_mock_response(prompt, system_prompt)
    
    def generate_structured(
        self,
        prompt: str,
        system_prompt: str,
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate structured JSON response using OpenRouter API.
        
        Args:
            prompt: User prompt
            system_prompt: System prompt with schema instructions
            schema: Expected JSON schema
            
        Returns:
            Parsed JSON response
        """
        # Use mock structured response if no API key
        if self.mock_mode:
            return self._generate_mock_structured(prompt, system_prompt, schema)

        full_prompt = f"""{system_prompt}

Respond ONLY with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

User Query: {prompt}

JSON Response:"""

        response = self.generate(full_prompt, temperature=0.3)
        
        try:
            # Try to parse JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response.strip())
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON response, returning empty dict")
            return {"error": "Failed to generate structured response"}
    
    def _generate_mock_structured(self, prompt: str, system_prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Case-pair-aware mock classifier.
        Parses doctrines/holdings from the prompt and applies rule-based relationship mapping.
        """
        prompt_lower = prompt.lower()

        # Detect relationship classification requests
        if "relationship" not in schema and "relationship" not in prompt_lower:
            return {"result": "Analysis completed", "status": "success"}

        # ── Extract doctrine keywords from the prompt ────────────────
        # The prompt typically contains case details with doctrine, holding, ratio
        # Define doctrine topic groups for classification
        DOCTRINE_GROUPS = {
            "privacy": ["privacy", "right to privacy", "personal liberty", "aadhaar", "data protection", "bodily integrity"],
            "surveillance": ["surveillance", "telephone tapping", "phone tapping", "monitoring", "domiciliary visits", "wiretapping"],
            "free_speech": ["freedom of speech", "free speech", "freedom of expression", "censorship", "article 19", "online speech", "digital speech"],
            "internet": ["internet shutdown", "internet access", "telecom suspension", "network restriction", "digital access", "4g restriction"],
            "due_process": ["due process", "fair trial", "bail", "detention", "habeas corpus", "natural justice"],
            "basic_structure": ["basic structure", "amending power", "constitutional amendment"],
            "equality": ["equality", "equal protection", "discrimination", "gender equality"],
            "criminal": ["death penalty", "self-incrimination", "narcoanalysis", "rape", "criminal"],
            "contract": ["contract", "misrepresentation", "damages", "breach", "foreseeability"],
            "federalism": ["federalism", "president's rule", "state rights", "article 356"],
        }

        # Find which doctrine groups are present in the prompt
        found_groups = set()
        for group, keywords in DOCTRINE_GROUPS.items():
            for kw in keywords:
                if kw in prompt_lower:
                    found_groups.add(group)
                    break

        # ── Rule-based relationship classification ───────────────────
        # Check for explicitly opposite holdings
        opposite_signals = [
            ("unconstitutional", "constitutional"),
            ("struck down", "upheld"),
            ("not a fundamental right", "fundamental right"),
            ("overruled", "established"),
        ]
        has_opposition = False
        for a, b in opposite_signals:
            if a in prompt_lower and b in prompt_lower:
                has_opposition = True
                break

        if has_opposition and len(found_groups) <= 2:
            return {
                "relationship": "doctrinal_contradiction",
                "explanation": "The cases reach explicitly opposite conclusions on the same legal principle — one upholds what the other strikes down.",
                "hierarchy_needed": True
            }

        # If only one doctrine group → same principle, different context
        if len(found_groups) == 1:
            group = list(found_groups)[0]
            # Check if one defines and another limits
            defines_signals = ["established", "recognized", "declared", "fundamental right"]
            limits_signals = ["proportionality", "reasonable restriction", "balanced", "limited", "permissible"]
            has_define = any(s in prompt_lower for s in defines_signals)
            has_limit = any(s in prompt_lower for s in limits_signals)

            if has_define and has_limit:
                return {
                    "relationship": "contextual_balancing",
                    "explanation": f"One case establishes the right while the other applies permissible limitations. Both coexist within the {group.replace('_', ' ')} doctrine.",
                    "hierarchy_needed": False
                }
            else:
                return {
                    "relationship": "contextual_application",
                    "explanation": f"Both cases address {group.replace('_', ' ')} but apply the principle in different factual contexts.",
                    "hierarchy_needed": False
                }

        # If two related groups (e.g., privacy + surveillance)
        related_pairs = {
            frozenset({"privacy", "surveillance"}): ("contextual_balancing", "One case establishes privacy as a fundamental right while the other addresses permissible surveillance within constitutional limits."),
            frozenset({"free_speech", "internet"}): ("contextual_application", "Both cases address digital rights and freedom of expression through different constitutional frameworks."),
            frozenset({"privacy", "internet"}): ("contextual_balancing", "One case establishes privacy rights, the other addresses internet access within the privacy framework."),
            frozenset({"free_speech", "surveillance"}): ("contextual_balancing", "One case protects free expression, the other allows surveillance restrictions within lawful limitations."),
        }
        for pair, (rel, expl) in related_pairs.items():
            if pair.issubset(found_groups):
                return {"relationship": rel, "explanation": expl, "hierarchy_needed": False}

        # If the groups are completely different
        if len(found_groups) >= 2:
            return {
                "relationship": "different_principles",
                "explanation": f"The cases address distinct legal doctrines ({', '.join(g.replace('_', ' ') for g in found_groups)}) with no direct overlap.",
                "hierarchy_needed": False
            }

        # Fallback
        return {
            "relationship": "interpretational_difference",
            "explanation": "Both cases address related legal principles but reach different interpretations based on their specific contexts.",
            "hierarchy_needed": False
        }

    def _generate_mock_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Query-topic-aware mock response generator with improved intent detection."""
        prompt_lower = prompt.lower()
        # Clean system prompt for indexing
        system_lower = system_prompt.lower() if system_prompt else ""
        
        # Combined context for keyword detection
        full_context = f"{system_lower} {prompt_lower}"

        # Priority 1: Contradiction analysis — extract topic from prompt
        if "contradict" in full_context or "conflict" in full_context:
            # ── Extract query topic ──────────────────────────────
            topic_map = {
                "internet": {
                    "signals": ["internet", "shutdown", "telecom", "digital", "network"],
                    "principle": "freedom of speech under Article 19(1)(a), including digital expression and restrictions such as internet shutdowns",
                    "article": "Article 19(1)(a)",
                    "analysis": "Indian courts consistently apply the proportionality doctrine to evaluate restrictions on free speech, including digital expression and internet access. The landmark Anuradha Bhasin judgment established that shutdown orders must satisfy necessity, proportionality, and legality, and must be published and periodically reviewed. Digital speech via the internet is afforded the same constitutional protection as offline speech (Shreya Singhal).",
                },
                "surveillance": {
                    "signals": ["surveillance", "tapping", "monitoring", "phone"],
                    "principle": "the right to privacy when balanced against government surveillance powers",
                    "article": "Article 21",
                    "analysis": "The Indian privacy doctrine evolved from Kharak Singh (1963, limited recognition) through Gobind (1975, implicit right) to Puttaswamy (2017, fundamental right). Courts consistently hold that surveillance must satisfy proportionality and be authorized by law.",
                },
                "privacy": {
                    "signals": ["privacy", "aadhaar", "personal liberty"],
                    "principle": "the right to privacy under the Constitution",
                    "article": "Article 21",
                    "analysis": "Privacy has been recognized as a fundamental right intrinsic to life and liberty under Article 21. Cases consistently apply a proportionality framework — the right exists but is subject to reasonable restrictions when there is a compelling state interest.",
                },
                "free_speech": {
                    "signals": ["speech", "expression", "censorship", "article 19"],
                    "principle": "freedom of speech and expression under the Constitution",
                    "article": "Article 19(1)(a)",
                    "analysis": "Courts have consistently upheld freedom of speech while recognizing permissible restrictions under Article 19(2). Online speech receives the same constitutional protection as offline speech (Shreya Singhal).",
                },
            }

            # Determine the primary topic (using partial signals)
            detected_topic = None
            for topic_key, topic_info in topic_map.items():
                if any(sig in prompt_lower for sig in topic_info["signals"]):
                    detected_topic = topic_info
                    break

            if not detected_topic:
                detected_topic = topic_map["privacy"]  # safe fallback

            # ── Extract case names from prompt ──────────────────
            import re
            case_names = re.findall(r'(?:case[_ ]name["\s:]+|Case[:\s]+)([A-Z][^"}\n]+)', prompt)
            case_a = case_names[0].strip() if len(case_names) > 0 else "Anuradha Bhasin v. UOI"
            case_b = case_names[1].strip() if len(case_names) > 1 else "Shreya Singhal v. UOI"

            return f"""## Contradiction Analysis

STEP 1 — Same Legal Principle?
Yes. The retrieved cases address {detected_topic['principle']} under {detected_topic['article']}.

STEP 2 — Mutually Incompatible Conclusions?
No. {case_a} and {case_b} do not reach mutually incompatible conclusions. They address the same constitutional principle from different angles — one establishing or affirming the right, and the other applying limitations or a proportionality test within the established framework.

STEP 3 — Judicial Hierarchy
The cases are from the same judicial system and the later decisions build upon (rather than overrule) the earlier ones.

STEP 4 — Verdict
Contradiction Exists: NO

{detected_topic['analysis']}

The cases are complementary: they represent doctrinal evolution and contextual application of the same legal principle, not irreconcilable conflicts. The later decisions apply the constitutional framework established by the Supreme Court."""
        
        elif "precedent" in full_context:
            return """## Relevant Precedents Found

Based on your query, the following precedents have been identified as most relevant:

### Primary Precedents:

1. **Justice K.S. Puttaswamy v. Union of India (2017)** - Supreme Court
   - Established: Right to privacy as a fundamental right under Article 21.
   - Relevance: Overruled ADM Jabalpur (to some extent) and Kharak Singh; essential for any modern privacy claim.

2. **Anuradha Bhasin v. Union of India (2020)** - Supreme Court
   - Established: Proportionality test for internet shutdowns.
   - Relevance: Key for cases involving digital access and administrative transparency.

3. **Shreya Singhal v. Union of India (2015)** - Supreme Court
   - Established: Online speech is protected equally under Article 19(1)(a).
   - Relevance: Foundation for digital freedom and striking down section 66A of the IT Act.

### Conclusion:
These cases form the foundation for the current legal framework in this area."""
        
        elif "compar" in full_context:
            return """## Case Comparison Analysis

| Aspect | Anuradha Bhasin | Shreya Singhal |
|--------|-----------------|----------------|
| Court | Supreme Court | Supreme Court |
| Year | 2020 | 2015 |
| Area | Internet Shutdown | Digital Speech |
| Core Test | Proportionality | Vagueness / Overbreadth |
| Verdict | Procedural Guardrails | Section 66A Struck Down |

### Detailed Analysis:

**Legal Issues Addressed:**
- Anuradha Bhasin optimized the administrative process for restricts on internet.
- Shreya Singhal protected citizens from arbitrary arrests for online speech.

**Court Reasoning:**
- Both applied Article 19(1)(a) robustly to the digital era.
- Bhasin balanced security vs rights, while Shreya focused on the chilling effect of vague laws.

**Key Differences:**
1. Focus on access (Bhasin) vs Content (Shreya).
2. Procedural transparency (Bhasin) vs Substantive right (Shreya)."""
        
        elif "evol" in full_context or "history" in full_context or "tempor" in full_context:
            return """## Legal Evolution Timeline

### 1963-1975: Minimalist Era
- **Kharak Singh (1963)**: 'Domestic visits' held constitutional; privacy not yet a fundamental right.
- **Gobind v. State of MP (1975)**: Right to privacy acknowledged but subject to 'compelling state interest'.

### 2015-2017: Recognition Phase  
- **Shreya Singhal (2015)**: Digital speech recognized as core constitutional right.
- **Puttaswamy (2017)**: Privacy unanimously declared a fundamental right under Article 21.

### 2020-Present: Proportionality Era
- **Anuradha Bhasin (2020)**: Every state restriction on rights must pass the 'test of proportionality'.
- **Digital Personal Data Protection (2023)**: Legislative framework catching up with judicial precedent.

### Summary:
The law has evolved from a state-centric focused approach (1960s) to a rights-centric proportionality framework (present)."""
        
        else:
            return f"""## Analysis Result

Thank you for your query regarding "{prompt[:60]}".

Based on your query, the Legal Assistant has retrieved specialized case data. You can explore this information through:

- **Contradiction Analysis**: To see if judicial rulings conflict.
- **Precedent Ranking**: To see the most binding authorities.
- **Case Comparison**: To see side-by-side legal reasoning.
- **Evolution Timeline**: To see how the law has changed over time.

Please state specifically if you want the "Evolution", "Comparison", or "Contradictions" for this topic."""
    
    def chat(self, messages: List[Dict[str, str]]) -> str:
        """
        Multi-message chat with OpenRouter API.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            
        Returns:
            Assistant response
        """
        if self.mock_mode:
            # Extract last user message and system prompt if exists
            last_message = ""
            system_prompt = ""
            
            for m in reversed(messages):
                if m["role"] == "user" and not last_message:
                    last_message = m["content"]
                elif m["role"] == "system" and not system_prompt:
                    system_prompt = m["content"]
            
            return self._generate_mock_response(last_message, system_prompt)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://legal-reasoning-system.local",
            "X-Title": "Contradiction-Aware Legal Reasoning System"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": self.max_tokens
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            data = response.json()
            if "choices" in data and len(data["choices"]) > 0:
                content = data["choices"][0]["message"]["content"]
                return content if content else self._generate_mock_response(last_message)
            else:
                logger.warning("No choices in response, using mock")
                return self._generate_mock_response(last_message)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenRouter API error: {e}")
            last_message = messages[-1]["content"] if messages else ""
            return self._generate_mock_response(last_message)
        except (KeyError, IndexError, TypeError) as e:
            logger.error(f"Response parsing error: {e}")
            return self._generate_mock_response(last_message)


# Singleton instance
llm_client = LLMClient()


def get_llm_client() -> LLMClient:
    """Get the singleton LLM client instance."""
    return llm_client

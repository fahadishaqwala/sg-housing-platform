from src.utils.llm_provider import llm
from src.utils.logging import logger
import json

class Router:
    """Decide: NLP-to-SQL or RAG?"""
    
    ROUTING_PROMPT = """You are a routing agent for a Singapore HDB analytics system.

Given a user question, decide which agent should handle it:
- NLP-TO-SQL: Questions about HDB resale data, prices, transactions, trends (analytics)
- RAG: Questions about HDB regulations, cooling measures, lease info, procedures (knowledge)
- HYBRID: Questions requiring both data + regulations

Respond ONLY with JSON: {{"route": "nlp_to_sql" | "rag" | "hybrid", "confidence": 0.0-1.0, "reasoning": "..."}}

Question: {question}

JSON:"""
    
    @staticmethod
    def _extract_json(text: str) -> dict:
        """Extract JSON from response."""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return json.loads(text.strip())
    
    @staticmethod
    def route(question: str) -> dict:
        """Determine which agent to use."""
        prompt = Router.ROUTING_PROMPT.format(question=question)
        response = llm.invoke([{"role": "user", "content": prompt}], temperature=0.2)
        
        try:
            parsed = Router._extract_json(response)
            logger.info("routing_decision", route=parsed.get("route"), confidence=parsed.get("confidence"))
            return parsed
        except json.JSONDecodeError:
            logger.error("routing_failed", response=response)
            return {"route": "nlp_to_sql", "confidence": 0.5, "reasoning": "Fallback to NLP-to-SQL"}

router = Router()

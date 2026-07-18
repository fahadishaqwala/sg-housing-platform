import json
from datetime import datetime
from src.utils.llm_provider import llm
from src.utils.databricks import db
from src.guardrails.sql_validator import SQLValidator
from src.config.settings import settings
from src.utils.logging import logger

class NLPToSQLAgent:
    def __init__(self, schema_path: str = "data/schema/star_schema.json"):
        with open(schema_path) as f:
            self.schema = json.load(f)
    
    def _build_schema_context(self) -> str:
        """Format schema for Claude."""
        lines = ["# Star Schema\n"]
        for table, cols in self.schema.items():
            lines.append(f"\n## {table}")
            for col, dtype in cols.items():
                lines.append(f"  - {col}: {dtype}")
        return "\n".join(lines)
    
    def translate_to_sql(self, user_question: str) -> dict:
        """NL → SQL via Claude."""
        schema_context = self._build_schema_context()
        
        prompt = f"""You are a Databricks SQL expert. Generate SQL to answer this question.

{schema_context}

Rules:
- Use table names WITHOUT schema prefix (just: fact_resale_transaction, not sg_housing.sg_housing.fact_resale_transaction)
- Only SELECT queries (read-only)
- Join dimensions via _sk (surrogate keys)
- Respond ONLY with JSON: {{"query": "...", "reasoning": "..."}}

Question: {user_question}

Response:"""
        
        response = llm.invoke([{"role": "user", "content": prompt}], temperature=0.2)
        
        try:
            parsed = json.loads(response)
            return {
                "success": True,
                "query": parsed.get("query"),
                "reasoning": parsed.get("reasoning"),
                "raw_response": response,
            }
        except json.JSONDecodeError:
            return {
                "success": False,
                "error": "Claude returned non-JSON",
                "raw_response": response,
            }
    
    def execute_with_guardrails(self, query: str) -> dict:
        """Validate + execute."""
        validation = SQLValidator.validate(query)
        
        if not validation["valid"]:
            return {
                "success": False,
                "error": f"Query validation failed: {validation['reason']}",
                "validation": validation,
            }
        
        result = db.execute(query)
        return {
            "success": result["success"],
            "data": result.get("data"),
            "row_count": result.get("row_count"),
            "error": result.get("error"),
            "validation": validation,
        }
    
    def query(self, user_question: str) -> dict:
        """Full pipeline: NL → SQL → validation → execution."""
        start_time = datetime.utcnow()
        
        # Step 1: Translate
        translation = self.translate_to_sql(user_question)
        if not translation["success"]:
            logger.error("translation_failed", question=user_question, reason=translation["error"])
            return {
                "success": False,
                "error": translation["error"],
                "question": user_question,
            }
        
        sql_query = translation["query"]
        
        # Step 2: Execute with guardrails
        execution = self.execute_with_guardrails(sql_query)
        
        # Step 3: Return audit trail
        result = {
            "success": execution["success"],
            "question": user_question,
            "generated_sql": sql_query,
            "reasoning": translation["reasoning"],
            "result": execution,
            "timestamp": start_time.isoformat(),
        }
        
        logger.info("agent_query_completed", question=user_question[:50], sql_valid=execution["validation"]["valid"], execution_success=execution["success"])
        
        return result

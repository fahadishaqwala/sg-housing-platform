import json
from difflib import SequenceMatcher
from src.utils.databricks import db

class EvalMetrics:
    @staticmethod
    def exact_sql_match(generated: str, expected: str) -> bool:
        """Exact SQL match (strict)."""
        gen_normalized = " ".join(generated.split()).upper()
        exp_normalized = " ".join(expected.split()).upper()
        return gen_normalized == exp_normalized
    
    @staticmethod
    def semantic_sql_match(generated: str, expected: str, threshold: float = 0.75) -> bool:
        """Fuzzy SQL match via string similarity."""
        gen_normalized = " ".join(generated.split()).upper()
        exp_normalized = " ".join(expected.split()).upper()
        ratio = SequenceMatcher(None, gen_normalized, exp_normalized).ratio()
        return ratio >= threshold
    
    @staticmethod
    def execution_match(generated_sql: str, expected_sql: str) -> dict:
        """Execute both queries, compare results."""
        gen_result = db.execute(generated_sql)
        exp_result = db.execute(expected_sql)
        
        if not gen_result["success"] or not exp_result["success"]:
            return {
                "match": False,
                "reason": "Execution failed",
                "gen_error": gen_result.get("error"),
                "exp_error": exp_result.get("error"),
            }
        
        gen_data = gen_result.get("data", [])
        exp_data = exp_result.get("data", [])
        
        match = gen_data == exp_data
        return {
            "match": match,
            "generated_rows": len(gen_data),
            "expected_rows": len(exp_data),
            "gen_data": gen_data[:1] if gen_data else None,
            "exp_data": exp_data[:1] if exp_data else None,
        }
    
    @staticmethod
    def hallucination_score(generated_sql: str, expected_sql: str, execution_result: dict) -> dict:
        """Detect hallucination: query executes but answers wrong question."""
        execution_ok = execution_result.get("match", False)
        sql_similar = EvalMetrics.semantic_sql_match(generated_sql, expected_sql, threshold=0.6)
        
        hallucination = execution_ok and not sql_similar
        
        return {
            "is_hallucination": hallucination,
            "execution_ok": execution_ok,
            "sql_similar": sql_similar,
            "confidence": "high" if hallucination else "low",
        }

eval_metrics = EvalMetrics()

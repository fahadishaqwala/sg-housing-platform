import re
from sqlglot import parse_one, exp

class SQLValidator:
    """Enforce read-only, scope, safety rules."""
    
    FORBIDDEN_KEYWORDS = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE", "TRUNCATE"]
    ALLOWED_SCHEMAS = ["sg_housing"]
    ALLOWED_TABLES = ["dim_date", "dim_flat", "dim_location", "fact_resale_transaction", "stg_hdb_resale", "hdb_resale_raw"]
    
    @staticmethod
    def is_read_only(query: str) -> bool:
        """Check if query is SELECT only."""
        for keyword in SQLValidator.FORBIDDEN_KEYWORDS:
            if re.search(rf"\b{keyword}\b", query, re.IGNORECASE):
                return False
        return True
    
    @staticmethod
    def uses_allowed_tables(query: str) -> bool:
        """Check if query only references allowed tables."""
        try:
            parsed = parse_one(query)
            tables = {t.name for t in parsed.find_all(exp.Table)}
            return all(t in SQLValidator.ALLOWED_TABLES for t in tables)
        except:
            return False
    
    @staticmethod
    def no_subqueries(query: str) -> bool:
        """Reject overly complex subqueries."""
        try:
            parsed = parse_one(query)
            subqueries = list(parsed.find_all(exp.Subquery))
            return len(subqueries) <= 2
        except:
            return False
    
    @staticmethod
    def validate(query: str) -> dict:
        """Full validation."""
        checks = {
            "read_only": SQLValidator.is_read_only(query),
            "allowed_tables": SQLValidator.uses_allowed_tables(query),
            "complexity": SQLValidator.no_subqueries(query),
        }
        
        passed = all(checks.values())
        return {
            "valid": passed,
            "checks": checks,
            "query": query if passed else None,
            "reason": next((k for k, v in checks.items() if not v), None) if not passed else None,
        }

from databricks import sql
from src.config.settings import settings
from src.utils.logging import logger

class DatabricksConnection:
    _conn = None
    
    @classmethod
    def get_connection(cls):
        if cls._conn is None:
            cls._conn = sql.connect(
                server_hostname=settings.databricks_host,
                http_path=settings.databricks_http_path,
                auth_type="pat",
                personal_access_token=settings.databricks_token,
            )
            logger.info("databricks_connected", host=settings.databricks_host)
        return cls._conn
    
    @classmethod
    def execute(cls, query: str) -> dict:
        """Execute query, return rows as list of dicts."""
        conn = cls.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute(query)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            
            results = [dict(zip(columns, row)) for row in rows]
            
            logger.info("query_executed", query=query[:100], row_count=len(results))
            return {"success": True, "data": results, "row_count": len(results)}
            
        except Exception as e:
            logger.error("query_error", error=str(e), query=query[:100])
            return {"success": False, "error": str(e)}

db = DatabricksConnection()

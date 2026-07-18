import json
from src.utils.databricks import db
from src.config.settings import settings

class SchemaIntrospector:
    def __init__(self):
        self.catalog = settings.databricks_catalog
        self.schema = settings.databricks_schema
    
    def get_tables(self) -> list:
        """List all tables in schema."""
        query = f"SHOW TABLES IN {self.catalog}.{self.schema}"
        result = db.execute(query)
        return [row["tableName"] for row in result["data"]]
    
    def get_columns(self, table: str) -> dict:
        """Get columns + types for table."""
        query = f"DESCRIBE TABLE {self.catalog}.{self.schema}.{table}"
        result = db.execute(query)
        return {row["col_name"]: row["data_type"] for row in result["data"]}
    
    def introspect_schema(self) -> dict:
        """Full schema as JSON."""
        schema = {}
        for table in self.get_tables():
            schema[table] = self.get_columns(table)
        return schema
    
    def save_to_file(self, filepath: str = "data/schema/star_schema.json"):
        """Save schema JSON."""
        schema = self.introspect_schema()
        with open(filepath, "w") as f:
            json.dump(schema, f, indent=2)
        return filepath

if __name__ == "__main__":
    introspector = SchemaIntrospector()
    filepath = introspector.save_to_file()
    print(f"✓ Schema saved to {filepath}")

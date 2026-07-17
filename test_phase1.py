#!/usr/bin/env python3
import sys
from dotenv import load_dotenv

# Load .env FIRST
load_dotenv()

from src.utils.logging import setup_logging
from src.utils.bedrock_mock import bedrock
from src.utils.databricks import db
from src.config.settings import settings

setup_logging()

print("Testing Bedrock...")
try:
    response = bedrock.invoke(
        messages=[{"role": "user", "content": "Say 'Bedrock works' and stop."}],
        max_tokens=100
    )
    print(f"✓ Bedrock: {response}")
except Exception as e:
    print(f"✗ Bedrock failed: {e}")
    sys.exit(1)

print("\nTesting Databricks...")
try:
    result = db.execute(f"SELECT COUNT(*) as count FROM {settings.databricks_catalog}.{settings.databricks_schema}.fact_resale_transaction")
    if result["success"]:
        print(f"✓ Databricks: {result['data'][0]['count']} rows")
    else:
        print(f"✗ Databricks error: {result['error']}")
        sys.exit(1)
except Exception as e:
    print(f"✗ Databricks failed: {e}")
    sys.exit(1)

print("\n✓ Phase 1 foundation ready")

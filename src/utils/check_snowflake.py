import os
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

conn = snowflake.connector.connect(
    account=os.environ["SNOWFLAKE_ACCOUNT"],
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PASSWORD"],
    warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
    database=os.environ["SNOWFLAKE_DATABASE"],
    schema=os.environ["SNOWFLAKE_SCHEMA"],
    role=os.environ["SNOWFLAKE_ROLE"],
)

cur = conn.cursor()
cur.execute("""
    SELECT CURRENT_VERSION(), CURRENT_ACCOUNT(), CURRENT_DATABASE(), CURRENT_SCHEMA()
""")
row = cur.fetchone()
print(f"Snowflake version: {row[0]}")
print(f"Account:           {row[1]}")
print(f"Database:          {row[2]}")
print(f"Schema:            {row[3]}")
cur.close()
conn.close()
print("\n✓ Snowflake connection works")

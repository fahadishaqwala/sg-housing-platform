import os
from databricks import sql
from dotenv import load_dotenv

load_dotenv()

with sql.connect(
    server_hostname=os.environ["DATABRICKS_SERVER_HOSTNAME"],
    http_path=os.environ["DATABRICKS_HTTP_PATH"],
    access_token=os.environ["DATABRICKS_TOKEN"],
) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT current_catalog(), current_schema(), current_user()")
        print(cur.fetchone())
print("✓ Databricks connection works")


"""
HDB Resale Transactions — ingestion pipeline.

Flow:
  1. Paginate data.gov.sg datastore_search API → collect all records
  2. Save CSV locally + upload to S3 (canonical raw store)
  3. Load into Databricks Delta table

Run: python -m src.ingestion.load_hdb
"""

import os
from datetime import datetime
from pathlib import Path

import boto3
import pandas as pd
import requests
from databricks import sql
from dotenv import load_dotenv

load_dotenv()

DATASET_ID = "d_8b84c4ee58e3cfc0ece0d773c8ca6abc"
API_URL = "https://data.gov.sg/api/action/datastore_search"
PAGE_SIZE = 10_000

LOCAL_RAW_PATH = Path("data/raw/hdb_resale.csv")
S3_BUCKET = os.environ["AWS_S3_BUCKET"]
S3_KEY = f"raw/hdb_resale/hdb_resale_{datetime.now():%Y%m%d}.csv"
DATABRICKS_CATALOG = os.environ["DATABRICKS_CATALOG"]
DATABRICKS_SCHEMA = os.environ["DATABRICKS_SCHEMA"]
TABLE_NAME = "hdb_resale_raw"


def fetch_all_records(dataset_id: str) -> pd.DataFrame:
    print(f"[1/4] Fetching from data.gov.sg (dataset {dataset_id})...")
    all_records = []
    offset = 0
    total = None

    while True:
        r = requests.get(API_URL, params={
            "resource_id": dataset_id,
            "limit": PAGE_SIZE,
            "offset": offset,
        })
        r.raise_for_status()
        payload = r.json()["result"]
        records = payload["records"]

        if total is None:
            total = payload["total"]
            print(f"  Total records: {total:,}")

        all_records.extend(records)
        print(f"  Fetched {len(all_records):,} / {total:,}", end="\r")

        if len(all_records) >= total or not records:
            break
        offset += PAGE_SIZE

    print()
    df = pd.DataFrame(all_records)
    # Drop the auto-added _id column the API returns
    df = df.drop(columns=["_id"], errors="ignore")
    print(f"  ✓ Got {len(df):,} rows, columns: {list(df.columns)}")
    return df


def save_and_upload(df: pd.DataFrame, local_path: Path, bucket: str, key: str) -> None:
    print(f"[2/4] Saving local copy + uploading to S3...")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(local_path, index=False)
    print(f"  ✓ Saved {local_path} ({local_path.stat().st_size / 1024 / 1024:.1f} MB)")

    s3 = boto3.client("s3", region_name=os.environ["AWS_DEFAULT_REGION"])
    s3.upload_file(str(local_path), bucket, key)
    print(f"  ✓ Uploaded to s3://{bucket}/{key}")


def load_to_databricks(df: pd.DataFrame, catalog: str, schema: str, table: str) -> None:
    print(f"[3/4] Loading into {catalog}.{schema}.{table}...")

    # Type normalization
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.date
    df["floor_area_sqm"] = pd.to_numeric(df["floor_area_sqm"], errors="coerce")
    df["lease_commence_date"] = pd.to_numeric(df["lease_commence_date"], errors="coerce").astype("Int64")
    df["resale_price"] = pd.to_numeric(df["resale_price"], errors="coerce")

    with sql.connect(
        server_hostname=os.environ["DATABRICKS_SERVER_HOSTNAME"],
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
        catalog=catalog,
        schema=schema,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(f"DROP TABLE IF EXISTS {table}")
            cur.execute(f"""
                CREATE TABLE {table} (
                    month               DATE,
                    town                STRING,
                    flat_type           STRING,
                    block               STRING,
                    street_name         STRING,
                    storey_range        STRING,
                    floor_area_sqm      DOUBLE,
                    flat_model          STRING,
                    lease_commence_date INT,
                    remaining_lease     STRING,
                    resale_price        DOUBLE
                ) USING DELTA
            """)
            print(f"  ✓ Created Delta table")

            insert_sql = f"""
                INSERT INTO {table}
                (month, town, flat_type, block, street_name, storey_range,
                 floor_area_sqm, flat_model, lease_commence_date, remaining_lease, resale_price)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            rows = list(df.itertuples(index=False, name=None))
            batch_size = 1000
            for i in range(0, len(rows), batch_size):
                cur.executemany(insert_sql, rows[i:i + batch_size])
                print(f"    Inserted {min(i + batch_size, len(rows)):,} / {len(rows):,}", end="\r")
            print()

def load_to_databricks_via_copy(s3_uri: str, catalog: str, schema: str, table: str) -> None:
    print(f"[3/4] Loading from {s3_uri} into {catalog}.{schema}.{table}...")

    # Get temporary session credentials (required by Databricks COPY INTO)
    sts = boto3.client("sts",
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        region_name=os.environ["AWS_DEFAULT_REGION"])
    creds = sts.get_session_token(DurationSeconds=3600)["Credentials"]

    with sql.connect(
        server_hostname=os.environ["DATABRICKS_SERVER_HOSTNAME"],
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
        catalog=catalog,
        schema=schema,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(f"DROP TABLE IF EXISTS {table}")
            cur.execute(f"""
                CREATE TABLE {table} (
                    month               DATE,
                    town                STRING,
                    flat_type           STRING,
                    block               STRING,
                    street_name         STRING,
                    storey_range        STRING,
                    floor_area_sqm      DOUBLE,
                    flat_model          STRING,
                    lease_commence_date INT,
                    remaining_lease     STRING,
                    resale_price        DOUBLE
                ) USING DELTA
            """)
            cur.execute(f"""
                COPY INTO {table}
                FROM (
                    SELECT
                        to_date(month, 'yyyy-MM') AS month,
                        town, flat_type, block, street_name, storey_range,
                        cast(floor_area_sqm AS DOUBLE) AS floor_area_sqm,
                        flat_model,
                        cast(lease_commence_date AS INT) AS lease_commence_date,
                        remaining_lease,
                        cast(resale_price AS DOUBLE) AS resale_price
                    FROM '{s3_uri}'
                    WITH (CREDENTIAL (
                        AWS_ACCESS_KEY = '{creds["AccessKeyId"]}',
                        AWS_SECRET_KEY = '{creds["SecretAccessKey"]}',
                        AWS_SESSION_TOKEN = '{creds["SessionToken"]}'
                    ))
                )
                FILEFORMAT = CSV
                FORMAT_OPTIONS ('header' = 'true')
            """)
            print(f"  ✓ Loaded via COPY INTO")

def verify(catalog: str, schema: str, table: str) -> None:
    print(f"[4/4] Verifying...")
    with sql.connect(
        server_hostname=os.environ["DATABRICKS_SERVER_HOSTNAME"],
        http_path=os.environ["DATABRICKS_HTTP_PATH"],
        access_token=os.environ["DATABRICKS_TOKEN"],
        catalog=catalog,
        schema=schema,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT COUNT(*), MIN(month), MAX(month),
                       COUNT(DISTINCT town), ROUND(AVG(resale_price), 0)
                FROM {table}
            """)
            row = cur.fetchone()
            print(f"  Total rows:       {row[0]:,}")
            print(f"  Date range:       {row[1]} → {row[2]}")
            print(f"  Distinct towns:   {row[3]}")
            print(f"  Avg resale price: ${row[4]:,.0f}")


if __name__ == "__main__":
    df = fetch_all_records(DATASET_ID)
    save_and_upload(df, LOCAL_RAW_PATH, S3_BUCKET, S3_KEY)
    s3_uri = f"s3://{S3_BUCKET}/{S3_KEY}"
    load_to_databricks_via_copy(s3_uri, DATABRICKS_CATALOG, DATABRICKS_SCHEMA, TABLE_NAME)
    verify(DATABRICKS_CATALOG, DATABRICKS_SCHEMA, TABLE_NAME)
    print("\n✓ HDB ingestion complete")


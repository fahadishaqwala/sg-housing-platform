"""
HDB Rental Transactions (2021–present) — ingestion pipeline.

Flow:
  1. Paginate data.gov.sg datastore_search API → collect all records
  2. Save CSV locally + upload to S3 (canonical raw store)
  3. Load into Snowflake via write_pandas
  4. Verify row count and sample rows

Run: python -m src.ingestion.load_hdb_rentals
"""

import os
from datetime import datetime
from pathlib import Path

import boto3
import pandas as pd
import requests
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from dotenv import load_dotenv

load_dotenv()

DATASET_ID = "d_c9f57187485a850908655db0e8cfe651"
API_URL = "https://data.gov.sg/api/action/datastore_search"
PAGE_SIZE = 10_000

LOCAL_RAW_PATH = Path("data/raw/hdb_rentals.csv")
S3_BUCKET = os.environ["AWS_S3_BUCKET"]
S3_KEY = f"raw/hdb_rentals/hdb_rentals_{datetime.now():%Y%m%d}.csv"

SNOWFLAKE_DATABASE = "MAS_DB"
SNOWFLAKE_SCHEMA = "PUBLIC"
TABLE_NAME = "HDB_RENTALS_RAW"


def _sf_connect() -> snowflake.connector.SnowflakeConnection:
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        database=SNOWFLAKE_DATABASE,
        schema=SNOWFLAKE_SCHEMA,
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
    )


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
    df = df.drop(columns=["_id"], errors="ignore")
    print(f"  ✓ Got {len(df):,} rows, columns: {list(df.columns)}")
    return df


def save_and_upload(df: pd.DataFrame, local_path: Path, bucket: str, key: str) -> None:
    print("[2/4] Saving local copy + uploading to S3...")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(local_path, index=False)
    print(f"  ✓ Saved {local_path} ({local_path.stat().st_size / 1024:.1f} KB)")

    s3 = boto3.client("s3", region_name=os.environ["AWS_DEFAULT_REGION"])
    s3.upload_file(str(local_path), bucket, key)
    print(f"  ✓ Uploaded to s3://{bucket}/{key}")


def load_to_snowflake(df: pd.DataFrame) -> None:
    print(f"[3/4] Loading into {SNOWFLAKE_DATABASE}.{SNOWFLAKE_SCHEMA}.{TABLE_NAME}...")
    df = df.copy()
    df.columns = [c.upper() for c in df.columns]

    conn = _sf_connect()
    try:
        success, nchunks, nrows, _ = write_pandas(
            conn, df, TABLE_NAME,
            database=SNOWFLAKE_DATABASE,
            schema=SNOWFLAKE_SCHEMA,
            auto_create_table=True,
            overwrite=True,
        )
        print(f"  ✓ Wrote {nrows:,} rows in {nchunks} chunk(s)")
    finally:
        conn.close()


def verify() -> None:
    print("[4/4] Verifying...")
    conn = _sf_connect()
    try:
        cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}")
        count = cur.fetchone()[0]
        print(f"  Total rows: {count:,}")

        cur.execute(f"SELECT * FROM {TABLE_NAME} LIMIT 5")
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        print(f"  Columns: {cols}")
        print("  Sample rows:")
        for row in rows:
            print(f"    {row}")
    finally:
        conn.close()


if __name__ == "__main__":
    df = fetch_all_records(DATASET_ID)
    save_and_upload(df, LOCAL_RAW_PATH, S3_BUCKET, S3_KEY)
    load_to_snowflake(df)
    verify()
    print("\n✓ HDB rentals ingestion complete")

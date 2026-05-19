"""
MAS Domestic Interest Rates — ingestion pipeline.

Flow:
  1. Fetch records from MAS public API (paginated with offset/limit)
  2. Save CSV locally + upload to S3 (canonical raw store)
  3. Load into Snowflake via write_pandas (bulk load equivalent)
  4. Verify row count, date range, and sample rate columns

Run: python -m src.ingestion.load_mas_rates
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

MAS_API_URL = (
    "https://eservices.mas.gov.sg/apimg-gw/server/mas"
    "/domestic_interest_rates/views/domestic_interest_rates"
)
PAGE_SIZE = 1_000

LOCAL_RAW_PATH = Path("data/raw/mas_interest_rates.csv")
S3_BUCKET = os.environ["AWS_S3_BUCKET"]
S3_KEY = f"raw/mas_interest_rates/mas_interest_rates_{datetime.now():%Y%m%d}.csv"

SNOWFLAKE_DATABASE = "MAS_DB"
SNOWFLAKE_SCHEMA = "PUBLIC"
TABLE_NAME = "INTEREST_RATES_RAW"


def _sf_connect() -> snowflake.connector.SnowflakeConnection:
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        database=SNOWFLAKE_DATABASE,
        schema=SNOWFLAKE_SCHEMA,
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
    )


def fetch_all_records() -> pd.DataFrame:
    print("[1/4] Fetching from MAS API...")
    all_records: list[dict] = []
    offset = 0
    total: int | None = None

    while True:
        r = requests.get(MAS_API_URL, params={
            "frequency": "monthly",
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

    # end_of_month arrives as "YYYY-MM" string; coerce to date
    df["end_of_month"] = pd.to_datetime(df["end_of_month"], format="%Y-%m", errors="coerce").dt.date

    # All remaining columns are rate values that arrive as strings; coerce to float
    for col in df.columns:
        if col != "end_of_month":
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # write_pandas matches by uppercase column name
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
        cur.execute(f"""
            SELECT
                COUNT(*),
                MIN(END_OF_MONTH),
                MAX(END_OF_MONTH),
                ROUND(AVG(PRIME_RATE), 4),
                ROUND(AVG(SAVINGS_RATE), 4)
            FROM {TABLE_NAME}
        """)
        row = cur.fetchone()
        print(f"  Total rows:       {row[0]:,}")
        print(f"  Date range:       {row[1]} → {row[2]}")
        print(f"  Avg prime rate:   {row[3]}")
        print(f"  Avg savings rate: {row[4]}")
    finally:
        conn.close()


if __name__ == "__main__":
    df = fetch_all_records()
    save_and_upload(df, LOCAL_RAW_PATH, S3_BUCKET, S3_KEY)
    load_to_snowflake(df)
    verify()
    print("\n✓ MAS interest rates ingestion complete")

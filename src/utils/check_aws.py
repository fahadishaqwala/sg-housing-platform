import os
import boto3
from dotenv import load_dotenv

load_dotenv()

s3 = boto3.client(
    "s3",
    aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    region_name=os.environ["AWS_DEFAULT_REGION"],
)

bucket = os.environ["AWS_S3_BUCKET"]

# Test 1: List buckets (proves credentials work)
buckets = s3.list_buckets()
bucket_names = [b["Name"] for b in buckets["Buckets"]]
print(f"Buckets accessible: {bucket_names}")
assert bucket in bucket_names, f"Bucket {bucket} not found in account"

# Test 2: Write a tiny object (proves write permissions)
s3.put_object(Bucket=bucket, Key="health-check/hello.txt", Body=b"hello from sg-housing")
print(f"✓ Wrote test object to s3://{bucket}/health-check/hello.txt")

# Test 3: Read it back (proves read permissions)
obj = s3.get_object(Bucket=bucket, Key="health-check/hello.txt")
content = obj["Body"].read().decode()
print(f"✓ Read back: {content!r}")

print("\n✓ AWS connection works end-to-end")


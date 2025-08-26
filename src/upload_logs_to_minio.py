import os
from minio import Minio
from minio.error import S3Error
from dotenv import load_dotenv

from datetime import datetime

def upload_logs_to_minio(logs_dir, market, brand, minio_bucket="crawlers_logs"):
    """
    Move log files matching the pattern pipeline_<market>_<brand>_<yyyymmdd>.log to a MinIO bucket.
    """
    load_dotenv()
    minio_endpoint = os.getenv("MINIO_ENDPOINT", "minio:9000")
    minio_access_key = os.getenv("MINIO_ROOT_USER")
    minio_secret_key = os.getenv("MINIO_ROOT_PASSWORD")
    minio_secure = os.getenv("MINIO_SECURE", "False").lower() == "true"

    client = Minio(
        minio_endpoint,
        access_key=minio_access_key,
        secret_key=minio_secret_key,
        secure=minio_secure
    )

    # Ensure bucket exists
    if not client.bucket_exists(minio_bucket):
        client.make_bucket(minio_bucket)

    # Pattern: pipeline_<market>_<brand>_<yyyymmdd>.log
    for fname in os.listdir(logs_dir):
        if fname.startswith(f"pipeline_{market}_{brand}_") and fname.endswith(".log"):
            file_path = os.path.join(logs_dir, fname)
            try:
                client.fput_object(minio_bucket, fname, file_path)
                print(f"Uploaded {fname} to bucket {minio_bucket}.")
            except S3Error as err:
                print(f"Failed to upload {fname}: {err}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Upload log files to MinIO bucket crawlers_logs.")
    parser.add_argument("--logs_dir", type=str, default="logs", help="Directory containing log files.")
    parser.add_argument("--market", type=str, required=True, help="Market name (e.g., FRA)")
    parser.add_argument("--brand", type=str, required=True, help="Brand name (e.g., cartier)")
    args = parser.parse_args()
    upload_logs_to_minio(args.logs_dir, args.market, args.brand)

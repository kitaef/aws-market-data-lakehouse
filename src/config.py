import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    aws_endpoint_url: str | None
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str
    s3_bucket_name: str


def get_settings() -> Settings:
    """Load runtime settings, defaulting to the local MinIO stack."""
    endpoint = os.getenv("AWS_ENDPOINT_URL", "http://minio:9000")
    if endpoint.strip().lower() in {"", "none"}:
        endpoint = None

    return Settings(
        aws_endpoint_url=endpoint,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "minioadmin"),
        aws_secret_access_key=os.getenv(
            "AWS_SECRET_ACCESS_KEY", "minioadmin"
        ),
        aws_region=os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1")),
        s3_bucket_name=os.getenv("S3_BUCKET_NAME", "market-data-lakehouse"),
    )

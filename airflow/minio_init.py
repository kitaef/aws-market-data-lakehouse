import logging
import os
import time

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    bucket = os.getenv("S3_BUCKET_NAME", "market-data-lakehouse")
    client = boto3.client(
        "s3",
        endpoint_url=os.getenv("AWS_ENDPOINT_URL", "http://minio:9000"),
        region_name=os.getenv("AWS_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "minioadmin"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin"),
        config=Config(s3={"addressing_style": "path"}),
    )

    for attempt in range(1, 31):
        try:
            client.head_bucket(Bucket=bucket)
            logger.info("Bucket already exists: %s", bucket)
            return
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            status_code = exc.response.get("ResponseMetadata", {}).get(
                "HTTPStatusCode"
            )
            if error_code in {"404", "NoSuchBucket", "NotFound"} or status_code == 404:
                client.create_bucket(Bucket=bucket)
                logger.info("Created bucket: %s", bucket)
                return
            raise
        except BotoCoreError:
            if attempt == 30:
                raise
            logger.warning("Object storage not ready (attempt %s/30)", attempt)
            time.sleep(2)

    raise RuntimeError("Object storage did not become available")


if __name__ == "__main__":
    main()

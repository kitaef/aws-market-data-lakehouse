import io
import logging
from datetime import UTC, datetime
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.config import get_settings
from src.validator import validate_rates

logger = logging.getLogger(__name__)


def transform_rates(payload: dict[str, Any]) -> pd.DataFrame:
    """Normalize Frankfurter JSON into the curated fx_rates schema."""
    base = str(payload.get("base", "")).upper()
    rate_date = str(payload.get("date", ""))
    rates = payload.get("rates")

    if not base or not rate_date or not isinstance(rates, dict):
        raise ValueError("API payload must contain base, date, and rates")

    ingested_at = datetime.now(UTC).isoformat()
    rows = [
        {
            "base_currency": base,
            "target_currency": str(currency).upper(),
            "rate": float(rate),
            "rate_date": rate_date,
            "ingested_at": ingested_at,
        }
        for currency, rate in rates.items()
    ]
    df = pd.DataFrame(rows)
    validate_rates(df)
    return df


def write_to_s3(df: pd.DataFrame, execution_date: str) -> str:
    import boto3

    settings = get_settings()
    year, month, day = execution_date.split("-")
    key = f"curated/fx_rates/year={year}/month={month}/day={day}/rates.parquet"

    table = pa.Table.from_pandas(df, preserve_index=False)
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    buffer.seek(0)

    client_kwargs = {
        "region_name": settings.aws_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }
    if settings.aws_endpoint_url:
        client_kwargs["endpoint_url"] = settings.aws_endpoint_url

    s3 = boto3.client("s3", **client_kwargs)
    s3.put_object(
        Bucket=settings.s3_bucket_name,
        Key=key,
        Body=buffer.getvalue(),
        ContentType="application/vnd.apache.parquet",
    )

    location = f"s3://{settings.s3_bucket_name}/{key}"
    logger.info("Wrote Parquet object", extra={"location": location, "rows": len(df)})
    return location


def transform_validate_and_load(
    payload: dict[str, Any], execution_date: str
) -> str:
    df = transform_rates(payload)
    return write_to_s3(df, execution_date)

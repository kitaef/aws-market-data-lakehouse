import logging
import os

from airflow.providers.amazon.aws.hooks.athena import AthenaHook
from airflow.sdk import dag, get_current_context, task
from pendulum import datetime

from src.extractor import fetch_exchange_rates
from src.transformer import transform_validate_and_load

logger = logging.getLogger(__name__)


@dag(
    dag_id="market_data_etl",
    schedule="@daily",
    start_date=datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    default_args={"retries": 2},
    tags=["portfolio", "fx", "lakehouse"],
)
def market_data_etl():
    @task
    def extract_fx_rates():
        execution_date = get_current_context()["ds"]
        return fetch_exchange_rates(execution_date)

    @task
    def transform_validate_and_load_task(payload: dict):
        execution_date = get_current_context()["ds"]
        return transform_validate_and_load(payload, execution_date)

    @task
    def sync_glue_partitions():
        endpoint = os.getenv("AWS_ENDPOINT_URL", "")
        if endpoint:
            logger.info("Local/MinIO mode: skipping AWS Athena partition repair")
            return "SKIPPED_LOCAL_MINIO"

        athena = AthenaHook(
            aws_conn_id="aws_default",
            region_name=os.getenv("AWS_REGION", "us-east-1"),
        )
        athena.run_query(
            query="MSCK REPAIR TABLE fx_rates",
            query_context={"Database": "market_data"},
        )
        return "MSCK REPAIR TABLE fx_rates"

    payload = extract_fx_rates()
    loaded = transform_validate_and_load_task(payload)
    sync_glue_partitions().set_upstream(loaded)


market_data_etl()

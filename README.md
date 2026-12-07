# AWS Market Data Lakehouse

[![CI](https://github.com/kitaef/aws-market-data-lakehouse/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)

A production-oriented reference architecture for repeatable financial and market-data ingestion. It extracts daily FX rates from the free [Frankfurter API](https://frankfurter.app), normalizes and validates them, writes partitioned Snappy Parquet data, and exposes it through AWS Glue and Athena. The local-first demo runs against MinIO; the same ETL code can target AWS S3. It demonstrates an architecture and workflow, not a deployed brokerage or trading system.

## Business Problem

Analytics teams need a reproducible daily history of foreign-exchange rates without relying on an API key or a commercial vendor. This reference implementation demonstrates a repeatable ingest, quality gate, governed storage layout, and query-ready analytics path.

## What This Demonstrates

- **End-to-end ownership:** scheduled extraction, transformation, validation, storage, catalog integration, and analytics.
- **Financial-data quality controls:** rejects missing or invalid rates and duplicate currency/date records before writing.
- **Replayable daily loads:** the execution date determines the source request and Hive-style output partition, so rerunning a day replaces that day's object.
- **Local/cloud parity:** Docker and MinIO support development without AWS resources; environment-based configuration switches the ETL client to AWS S3.
- **Infrastructure and governance:** Terraform describes S3, Glue, Athena, and Lake Formation permissions instead of relying on console-only setup.

## Architecture

```mermaid
flowchart LR
    A[Frankfurter API] -->|Daily JSON| B[Apache Airflow]
    B --> C[Python Extract]
    C --> D[Validate and Transform]
    D -->|Snappy Parquet| E[(S3 / MinIO)]
    E --> F[AWS Glue Data Catalog]
    F --> G[Amazon Athena]
    G --> H[Analytics and BI]
```

The local layout follows a Hive-style partition key:

```text
s3://market-data-lakehouse/
└── curated/fx_rates/year=YYYY/month=MM/day=DD/rates.parquet
```

## Run Evidence

These screenshots show a successful local pipeline run and its MinIO output. They are included here so the results can be reviewed without starting Docker.

### Successful Airflow DAG Run

![Airflow DAG run with all three tasks successful](docs/airflow.png)

### Parquet Object in MinIO

![MinIO object browser showing the partitioned rates.parquet object](docs/S3.png)

### Parquet Data Preview

![Preview of the curated FX rates in Parquet](docs/parquet.png)

## Tech Stack

- Python 3.11, Pandas, NumPy, PyArrow
- Boto3 and AWS S3-compatible APIs
- Apache Airflow 3.4.0 with the TaskFlow SDK and Amazon provider 9.41.0
- PostgreSQL and Docker Compose
- MinIO for local object storage
- AWS S3, Glue, Athena, Lake Formation, and Terraform
- Pytest and Ruff

## Repository Layout

| Path | Purpose |
|---|---|
| `src/` | Extraction, configuration, transformation, validation, and S3 loading |
| `airflow/dags/` | Daily orchestration DAG |
| `terraform/` | AWS lakehouse and data-governance infrastructure |
| `sql/` | Athena analytical queries |
| `tests/` | Pipeline unit tests |
| `docs/` | Screenshots of the successful Airflow run and curated data |

## Quickstart

Requirements: Docker Desktop with Compose and Python 3.11 available in PowerShell.

```powershell
Copy-Item .env.example .env
$jwtSecret = python -c "import secrets; print(secrets.token_urlsafe(48))"
$apiSecret = python -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^AIRFLOW_JWT_SECRET=.*$', "AIRFLOW_JWT_SECRET=$jwtSecret" | Set-Content -Encoding ascii .env
(Get-Content .env) -replace '^AIRFLOW_API_SECRET_KEY=.*$', "AIRFLOW_API_SECRET_KEY=$apiSecret" | Set-Content -Encoding ascii .env
docker compose down --remove-orphans
docker compose up --build
```

Open:

- Airflow: <http://localhost:8080> (username `admin`; the generated password is printed in `docker compose logs airflow-api-server`)
- MinIO console: <http://localhost:9001> (`minioadmin` / `minioadmin`)

The `minio-init` service creates `market-data-lakehouse`. The Compose MinIO service builds a pinned upstream release from source. Airflow 3 runs separate API-server, scheduler, DAG-processor, and triggerer services; the scheduler points task execution to the API server's internal Compose endpoint. All Airflow services share `AIRFLOW_API_SECRET_KEY` so the API server can verify task-log requests from the scheduler and triggerer. The API server generates the local `admin` password on startup; read it in its logs. Both Airflow secrets are generated locally and stored in `.env`, which is excluded from version control.

The first run migrates the Airflow metadata database; back up the local PostgreSQL volume first if you need to keep existing Airflow 2 history. `docker compose down --remove-orphans` preserves named volumes; do not add `-v` if you want to retain that metadata.

The dependency versions used by the ETL and Airflow image are pinned in `requirements.txt`. Run the project checks in the Airflow container:

```powershell
docker compose exec airflow-api-server pytest -q /opt/airflow/tests
docker compose exec airflow-api-server ruff check /opt/airflow
```

Unpause and trigger `market_data_etl` in Airflow. Local runs write to the `AWS_ENDPOINT_URL`; Athena/Glue partition synchronization is skipped locally.

## AWS Deployment

Configure AWS credentials and a Lake Formation-capable role, then:

```bash
cd terraform
terraform init
terraform plan \
  -var="data_analyst_role_arn=arn:aws:iam::123456789012:role/DataAnalyst"
terraform apply \
  -var="data_analyst_role_arn=arn:aws:iam::123456789012:role/DataAnalyst"
```

For AWS execution, set `AWS_ENDPOINT_URL` and `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` through an appropriate Airflow connection or IAM role, keep `S3_BUCKET_NAME` set to the Terraform-created bucket, and set `AWS_REGION`.

## Sample Athena Queries

Three complete examples are available in [`sql/analytics_queries.sql`](sql/analytics_queries.sql):

1. Daily latest rates using Hive partition filters.
2. Seven-day moving averages and day-over-day percentage changes.
3. Currency volatility ranking by standard deviation.

Example:

```sql
SELECT target_currency, rate, rate_date
FROM market_data.fx_rates
WHERE year = '2026' AND month = '12' AND day = '07'
ORDER BY target_currency;
```

The local MinIO snapshot currently contains the `2026-12-07` partition (29 currency rates). The volatility query needs at least two daily observations per currency, so it returns no rows until more history is loaded.

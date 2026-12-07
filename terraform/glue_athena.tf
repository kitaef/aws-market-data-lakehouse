resource "aws_glue_catalog_database" "market_data" {
  name        = "market_data"
  description = "Curated market and foreign exchange data"
}

resource "aws_glue_catalog_table" "fx_rates" {
  name          = "fx_rates"
  database_name = aws_glue_catalog_database.market_data.name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    classification      = "parquet"
    parquet_compression = "SNAPPY"
    projection_enabled  = "true"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.lakehouse.id}/curated/fx_rates/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
      parameters = {
        "serialization.format" = "1"
      }
    }

    columns {
      name = "base_currency"
      type = "string"
    }
    columns {
      name = "target_currency"
      type = "string"
    }
    columns {
      name = "rate"
      type = "double"
    }
    columns {
      name = "rate_date"
      type = "string"
    }
    columns {
      name = "ingested_at"
      type = "string"
    }
  }

  partition_keys {
    name = "year"
    type = "string"
  }
  partition_keys {
    name = "month"
    type = "string"
  }
  partition_keys {
    name = "day"
    type = "string"
  }
}

resource "aws_s3_bucket" "athena_results" {
  bucket = "${var.project_name}-${var.environment}-athena-results-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "athena_results" {
  bucket = aws_s3_bucket.athena_results.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_athena_workgroup" "market_data" {
  name = var.athena_workgroup_name

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.athena_results.id}/query-results/"
      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }
}

resource "aws_lakeformation_resource" "lakehouse" {
  arn                     = aws_s3_bucket.lakehouse.arn
  use_service_linked_role = true
}

resource "aws_lakeformation_permissions" "table_select_describe" {
  principal = var.data_analyst_role_arn

  permissions = ["SELECT", "DESCRIBE"]

  table {
    database_name = aws_glue_catalog_database.market_data.name
    name          = aws_glue_catalog_table.fx_rates.name
  }
}

resource "aws_lakeformation_permissions" "column_governance_example" {
  principal = var.data_analyst_role_arn

  permissions = ["SELECT"]

  table_with_columns {
    database_name = aws_glue_catalog_database.market_data.name
    name          = aws_glue_catalog_table.fx_rates.name
    column_names  = ["base_currency", "target_currency", "rate", "rate_date"]
  }
}

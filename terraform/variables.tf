variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name used in resource names"
  type        = string
  default     = "aws-market-data-lakehouse"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "production"
}

variable "athena_workgroup_name" {
  description = "Athena workgroup name"
  type        = string
  default     = "market-data-analytics"
}

variable "data_analyst_role_arn" {
  description = "IAM role ARN granted Lake Formation access"
  type        = string
}

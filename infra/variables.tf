variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-1"
}

variable "project" {
  description = "Project name. Used as prefix for resources."
  type        = string
  default     = "sainapsis-orders"
}

variable "image_tag" {
  description = "Tag of the Lambda container image in ECR."
  type        = string
  default     = "latest"
}

variable "lambda_memory_mb" {
  description = "Memory size for the Lambda in MB. More memory = faster CPU."
  type        = number
  default     = 512
}

variable "lambda_timeout_seconds" {
  description = "Lambda timeout in seconds."
  type        = number
  default     = 30
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days. 7 keeps costs near zero."
  type        = number
  default     = 7
}

variable "lambda_role_arn" {
  description = "ARN of the IAM role for the Lambda function. On AWS Academy this is the pre-created LabRole."
  type        = string
  default     = "arn:aws:iam::106401275988:role/LabRole"
}

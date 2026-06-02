provider "aws" {
  region = var.aws_region
}

data "aws_caller_identity" "current" {}

locals {
  image_uri = "${aws_ecr_repository.lambda.repository_url}:${var.image_tag}"
}

# ---------------------------------------------------------------------------
# ECR - container registry for the Lambda image
# ---------------------------------------------------------------------------

resource "aws_ecr_repository" "lambda" {
  name                 = var.project
  image_tag_mutability = "MUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = false
  }
}

# ---------------------------------------------------------------------------
# DynamoDB - three tables, all PAY_PER_REQUEST
# ---------------------------------------------------------------------------

resource "aws_dynamodb_table" "orders" {
  name         = "${var.project}-orders"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }
}

resource "aws_dynamodb_table" "tickets" {
  name         = "${var.project}-tickets"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  attribute {
    name = "order_id"
    type = "S"
  }

  global_secondary_index {
    name            = "order_id-index"
    hash_key        = "order_id"
    projection_type = "ALL"
  }
}

resource "aws_dynamodb_table" "idempotency" {
  name         = "${var.project}-idempotency"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "key"

  attribute {
    name = "key"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}

resource "aws_dynamodb_table" "rules" {
  name         = "${var.project}-rules"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  attribute {
    name = "trigger_event"
    type = "S"
  }

  global_secondary_index {
    name            = "trigger_event-index"
    hash_key        = "trigger_event"
    projection_type = "ALL"
  }
}

# ---------------------------------------------------------------------------
# IAM - execution role for the Lambda function.
#
# DEPLOYMENT NOTE - AWS Academy constraint:
#
# AWS Academy's "voclabs" assumed-role does NOT have `iam:CreateRole`
# permission, so we cannot create a custom least-privilege role for the
# Lambda. Instead we use the pre-existing `LabRole` (passed via
# var.lambda_role_arn) which Academy provides with broad permissions
# covering Lambda execution, DynamoDB, CloudWatch Logs, and X-Ray.
#
# The block below is what the production-grade configuration would look
# like: a dedicated role with three policies attached (basic Lambda
# execution, X-Ray write, and an inline DynamoDB policy scoped to only
# this app's tables and the order_id GSI). Outside of Academy this
# would be uncommented and `aws_lambda_function.api.role` would point
# to `aws_iam_role.lambda.arn` instead of `var.lambda_role_arn`.
# ---------------------------------------------------------------------------

# resource "aws_iam_role" "lambda" {
#   name = "${var.project}-lambda-role"
#
#   assume_role_policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [{
#       Effect = "Allow"
#       Principal = {
#         Service = "lambda.amazonaws.com"
#       }
#       Action = "sts:AssumeRole"
#     }]
#   })
# }
#
# resource "aws_iam_role_policy_attachment" "lambda_basic" {
#   role       = aws_iam_role.lambda.name
#   policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
# }
#
# resource "aws_iam_role_policy_attachment" "lambda_xray" {
#   role       = aws_iam_role.lambda.name
#   policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
# }
#
# resource "aws_iam_role_policy" "lambda_dynamodb" {
#   name = "${var.project}-lambda-dynamodb"
#   role = aws_iam_role.lambda.id
#
#   policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [{
#       Effect = "Allow"
#       Action = [
#         "dynamodb:GetItem",
#         "dynamodb:PutItem",
#         "dynamodb:Query",
#         "dynamodb:Scan",
#         "dynamodb:DeleteItem",
#         "dynamodb:UpdateItem",
#       ]
#       Resource = [
#         aws_dynamodb_table.orders.arn,
#         aws_dynamodb_table.tickets.arn,
#         "${aws_dynamodb_table.tickets.arn}/index/*",
#         aws_dynamodb_table.idempotency.arn,
#         aws_dynamodb_table.rules.arn,
#         "${aws_dynamodb_table.rules.arn}/index/*",
#       ]
#     }]
#   })
# }

# ---------------------------------------------------------------------------
# CloudWatch - log group with retention
# ---------------------------------------------------------------------------

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.project}"
  retention_in_days = var.log_retention_days
}

# ---------------------------------------------------------------------------
# Lambda - container-based function
# ---------------------------------------------------------------------------

resource "aws_lambda_function" "api" {
  function_name = var.project
  role          = var.lambda_role_arn
  package_type  = "Image"
  image_uri     = local.image_uri

  memory_size = var.lambda_memory_mb
  timeout     = var.lambda_timeout_seconds

  environment {
    variables = {
      STORAGE_BACKEND              = "dynamodb"
      DYNAMODB_ORDERS_TABLE        = aws_dynamodb_table.orders.name
      DYNAMODB_TICKETS_TABLE       = aws_dynamodb_table.tickets.name
      DYNAMODB_IDEMPOTENCY_TABLE   = aws_dynamodb_table.idempotency.name
      DYNAMODB_RULES_TABLE         = aws_dynamodb_table.rules.name
      POWERTOOLS_SERVICE_NAME      = var.project
      POWERTOOLS_METRICS_NAMESPACE = "SainapsisOrders"
      POWERTOOLS_LOG_LEVEL         = "INFO"
    }
  }

  tracing_config {
    mode = "Active"
  }

  depends_on = [
    aws_cloudwatch_log_group.lambda,
  ]
}

# ---------------------------------------------------------------------------
# API Gateway HTTP API
# ---------------------------------------------------------------------------

resource "aws_apigatewayv2_api" "api" {
  name          = var.project
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "default" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true
}

resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*"
}
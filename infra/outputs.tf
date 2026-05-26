output "api_url" {
  description = "Base URL of the deployed API. Append /health, /orders, etc."
  value       = aws_apigatewayv2_stage.default.invoke_url
}

output "ecr_repository_url" {
  description = "ECR repo to push the Lambda image to."
  value       = aws_ecr_repository.lambda.repository_url
}

output "lambda_function_name" {
  value = aws_lambda_function.api.function_name
}

output "log_group_name" {
  value = aws_cloudwatch_log_group.lambda.name
}

output "aws_account_id" {
  value = data.aws_caller_identity.current.account_id
}

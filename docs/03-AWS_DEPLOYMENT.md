# AWS Deployment Evidence

The deployed backend uses AWS serverless services: API Gateway HTTP API, AWS
Lambda, DynamoDB, ECR, CloudWatch Logs, CloudWatch Metrics, and X-Ray. Terraform
configuration lives in `infra/`.

## Deployment Flow

![Deployment flow diagram](img/deployment-flow-diagram.png)

## AWS Console Screenshots

The screenshots below document the deployed AWS resources.

### 10. DynamoDB Tables

![DynamoDB tables](img/10-dynamodb-tables.png)

### 11. DynamoDB Orders Items

![DynamoDB orders items](img/11-dynamodb-orders-items.png)

### 12. DynamoDB Tickets Items

![DynamoDB tickets items](img/12-dynamodb-tickets-items.png)

### 13. Lambda Overview

![Lambda overview](img/13-lambda-overview.png)

### 14. Lambda Monitoring

![Lambda monitoring](img/14-lambda-monitoring.png)

### 15. API Gateway Routes

![API Gateway routes](img/15-apigateway-routes.png)

### 16. CloudWatch Log Group

![CloudWatch log group](img/16-cloudwatch-log-group.png)


### 17. CloudWatch Metrics

![CloudWatch metrics](img/17-cloudwatch-metrics.png)

### 18. ECR Repository

![ECR repository](img/18-ecr-repo.png)

## Trace Evidence

The Lambda has X-Ray tracing enabled in Terraform. AWS Academy's `LabRole` may
not allow opening the CloudWatch Trace Map, so tracing evidence is captured in
CloudWatch Logs instead. Lambda `REPORT` lines include `XRAY TraceId`, and
application JSON logs include `xray_trace_id`.

The `support_ticket_created` screenshot in
[State Machine](02-STATE_MACHINE.md#4-verify-the-handler-log-in-cloudwatch)
shows this trace id alongside the business-rule log.

## CLI Evidence

### Health Check

Paste the output below after running:

```bash
curl -s https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/health | jq
```

```json
{
  "status": "ok"
}
```

### Terraform Outputs

```bash
cd infra
terraform output
```

```text
api_url = "https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com/"
aws_account_id = "106401275988"
ecr_repository_url = "106401275988.dkr.ecr.us-east-1.amazonaws.com/sainapsis-orders"
lambda_function_name = "sainapsis-orders"
log_group_name = "/aws/lambda/sainapsis-orders"
```

### Deploy Script

Paste the relevant final lines below after running:

```bash
cd infra
./deploy.sh
```

```text
...
==> Step 4/5: full terraform apply
data.aws_caller_identity.current: Reading...
aws_ecr_repository.lambda: Refreshing state... [id=sainapsis-orders]
aws_apigatewayv2_api.api: Refreshing state... [id=tpbd5wqy1b]
aws_dynamodb_table.idempotency: Refreshing state... [id=sainapsis-orders-idempotency]
aws_dynamodb_table.orders: Refreshing state... [id=sainapsis-orders-orders]
aws_dynamodb_table.tickets: Refreshing state... [id=sainapsis-orders-tickets]
aws_cloudwatch_log_group.lambda: Refreshing state... [id=/aws/lambda/sainapsis-orders]
data.aws_caller_identity.current: Read complete after 1s [id=106401275988]
aws_apigatewayv2_stage.default: Refreshing state... [id=$default]
aws_lambda_function.api: Refreshing state... [id=sainapsis-orders]
aws_lambda_permission.api_gateway: Refreshing state... [id=AllowExecutionFromAPIGateway]
aws_apigatewayv2_integration.lambda: Refreshing state... [id=16a16ks]
aws_apigatewayv2_route.default: Refreshing state... [id=3a9h74q]

No changes. Your infrastructure matches the configuration.

Terraform has compared your real infrastructure against your configuration and found no differences, so no changes are needed.

Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Outputs:

api_url = "https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com/"
aws_account_id = "106401275988"
ecr_repository_url = "106401275988.dkr.ecr.us-east-1.amazonaws.com/sainapsis-orders"
lambda_function_name = "sainapsis-orders"
log_group_name = "/aws/lambda/sainapsis-orders"
==> Step 5/5: refresh Lambda image

✅ Deployed.

API URL: https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com/

Test it:
  curl $(terraform output -raw api_url)/health
```

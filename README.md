# Sainapsis Order State Machine

REST API and frontend for an order processing state machine. The backend is a
Python/FastAPI service deployed on AWS Lambda with DynamoDB persistence,
Terraform infrastructure, Lambda Powertools observability, optimistic
concurrency, idempotent event processing, and an extendable event handler
registry.

> Backend engineering technical assessment. The implementation focuses on
> correctness, clear layering, AWS serverless evidence, and a small frontend
> that exercises the API.

## Live Deployment

Backend API:

```text
https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com/docs
```

Frontend UI:

```text
https://sainapsis-order-state-machine.vercel.app/
```

Demo video:

[![Demo video cover](docs/img/video-demo-cover.png)](https://youtu.be/9wvqzvBeEKA?si=FUN9ZTWqaqo1v_OI)

![Frontend home](docs/img/01-hero-home.png)

## Assessment Coverage

| Capability | Implementation | Evidence |
|---|---|---|
| Create order with `productIds` and `amount`, initial state `Pending` | `app/api/routers/orders.py`, `app/services/order_service.py` | `docs/img/02-create-order.png` |
| Process state transitions by `orderId`, `eventType`, and `metadata` | `POST /orders/{id}/events` | `docs/img/03-order-detail.png` |
| Reject invalid transitions | `app/domain/state_machine.py`, API exception handlers | HTTP `409` response from API/UI |
| Support concurrent event processing | DynamoDB conditional writes with `version` | Repository tests + `docs/01-ARCHITECTURE.md` |
| Create support ticket when `paymentFailed` and `amount > 1000` | `app/handlers/payment_failed_handler.py` | `docs/img/30-flow-3-tickets-table.png`, `docs/img/30-flow-4-cloudwatch-log-handler.png` |
| Keep event-specific logic extendable | `app/handlers/registry.py` | Handler registry docs |
| Use repository pattern for external interactions | `app/repositories/base.py` and implementations | Architecture docs |
| Maintain event log alongside current state | `Order.events` | DynamoDB order item + UI timeline |
| 3-layer separation of concerns | API, service/domain, repositories | `docs/01-ARCHITECTURE.md` |
| Frontend create form | `web/app/orders/new/page.tsx` | `docs/img/02-create-order.png` |
| Frontend state viewer and transition trigger | `web/app/orders/[id]/page.tsx` | `docs/img/03-order-detail.png` |
| Frontend state machine diagram | `web/components/StateMachineDiagram.tsx` | `docs/img/04-state-diagram-ui.png` |
| AWS serverless deployment | API Gateway, Lambda, DynamoDB, ECR | `docs/03-AWS_DEPLOYMENT.md` |
| Lambda Powertools observability | `app/observability.py` | CloudWatch logs, metrics, and trace IDs |

## Architecture

![Order state machine architecture](docs/img/architecture-diagram.png)

Deep dive: [Architecture](docs/01-ARCHITECTURE.md)

## State Machine

The state machine supports 11 states and 15 events. Invalid state/event pairs
are rejected, while `orderCancelledByUser` works as a universal cancellation
rule for non-terminal states.

![Order state machine](docs/state-machine.png)

Deep dive: [State Machine](docs/02-STATE_MACHINE.md)

## High-Value Payment Failure Evidence

This is the most important business-rule evidence: when a high-value order
receives `paymentFailed`, the order transitions to `Cancelled` and a support
ticket is created.

### Create high-value order
![Create high-value order](docs/img/30-flow-1-create-order-4999.png)

### Apply paymentFailed event
![Apply paymentFailed event](docs/img/30-flow-2-apply-payment-failed.png)

### DynamoDB support ticket
![DynamoDB support ticket](docs/img/30-flow-3-tickets-table.png)

### CloudWatch support ticket log
![CloudWatch support ticket log](docs/img/30-flow-4-cloudwatch-log-handler.png)

Capture instructions for these four images are in
[State Machine](docs/02-STATE_MACHINE.md#business-rule-high-value-payment-failure).

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness probe |
| `POST` | `/orders` | Create an order in `Pending` |
| `GET` | `/orders` | List orders |
| `GET` | `/orders/{id}` | Fetch one order |
| `POST` | `/orders/{id}/events` | Apply an event to an order |

Example:

```bash
API=https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com

curl -s "$API/health"

curl -s -X POST "$API/orders" \
  -H "content-type: application/json" \
  -d '{"product_ids":["sku-1"],"amount":1500}'
```

## Run Locally

Backend:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd web
cp .env.local.example .env.local
npm install
npm run dev
```

## Test

Backend:

```bash
pytest
```

Frontend:

```bash
cd web
npm run lint
npm run test
npm run build
```

Testing notes and evidence placeholder: [Testing](docs/05-TESTING.md)

## Deploy

```bash
cd infra
./deploy.sh
```

Terraform creates:

- ECR repository for the Lambda image.
- AWS Lambda function using the container image.
- API Gateway HTTP API.
- DynamoDB tables for orders, support tickets, and idempotency.
- CloudWatch log group with 1-week retention. 
- X-Ray tracing configuration; AWS Academy evidence is shown through CloudWatch
  log entries containing `XRAY TraceId` / `xray_trace_id`.

## Documentation

- [Architecture](docs/01-ARCHITECTURE.md)
- [State Machine](docs/02-STATE_MACHINE.md)
- [AWS Deployment Evidence](docs/03-AWS_DEPLOYMENT.md)
- [Frontend](docs/04-FRONTEND.md)
- [Testing](docs/05-TESTING.md)
- [Rule Engine - Decisions & Governance](docs/06-RULE_ENGINE.md)
- [Decision Log](docs/07-DECISION_LOG.md)

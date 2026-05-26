# Sainapsis Order State Machine

A REST API implementing an order processing state machine with concurrent event handling, an extensible event-handler registry, and a clean layered architecture.

> Backend technical assessment for Sainapsis.

## What it does

Manages orders through an 11-state lifecycle driven by 15 event triggers.
The state machine is strict - events that don't define a transition from
the current state are rejected with HTTP 409. Idempotent retries are
supported via the standard `Idempotency-Key` header.

A handler registry lets new business rules be added by writing a single
handler module - the example provided creates a support ticket whenever a
payment failure exceeds USD 1,000.

## Architecture

```
app/
├── domain/          # Pure business logic - entities, enums, state machine, exceptions
├── repositories/    # Persistence ports (ABC) + in-memory implementations
├── services/        # Orchestration: locks, transitions, handler dispatch
├── handlers/        # Decorator-registered event handlers
└── api/             # FastAPI layer: routers, schemas, exception handlers, DI
```
Strict dependency inversion: `api → services → repositories → domain`.
The domain layer depends on nothing from the outer layers.

## State Machine

![Order State Machine](docs/state-machine.png)

- **11 states:** `Pending`, `OnHold`, `PendingPayment`, `Confirmed`, `Processing`, `Shipped`, `Delivered`, `Returning`, `Returned`, `Refunded`, `Cancelled`.
- **15 events:** see [`app/domain/enums.py`](app/domain/enums.py).
- **Universal cancel rule:** any non-terminal state can transition to `Cancelled` via the `orderCancelledByUser` event. Terminal states (`Delivered`, `Returned`, `Refunded`, `Cancelled`) reject it.


## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET    | `/health` | Liveness probe |
| POST   | `/orders` | Create order in `Pending` |
| GET    | `/orders` | List all orders |
| GET    | `/orders/{id}` | Fetch one order |
| POST   | `/orders/{id}/events` | Apply event (advances state machine) |

Interactive docs at `http://localhost:8000/docs` once running.

### Error codes

| Status | When |
|--------|------|
| 404 | Order id does not exist |
| 409 | Event is not a valid transition from current state |
| 422 | Request body / path param failed validation |

All errors follow the shape:
```json
{
  "error": "invalid_transition",
  "message": "Event 'itemDispatched' is not valid from state 'Pending'.",
  "details": { "state": "Pending", "event": "itemDispatched" }
}
```

### Idempotency

`POST /orders/{id}/events` accepts an optional `Idempotency-Key` header.
The first call with a given key is processed normally; subsequent calls
with the same key return the cached result without re-applying the
transition or re-dispatching handlers. Errors are not cached so transient
failures can be retried.

 ## Running

### With Python directly

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### With Docker

```bash
docker build -t sainapsis-orders .
docker run -p 8000:8000 sainapsis-orders
```

## Testing

```bash
pytest                                  # full suite
pytest tests/unit                       # domain + service + repository unit tests
pytest tests/integration                # API tests via TestClient
```

Current count: ~235 tests covering the state machine exhaustively
(parametrized over every state × event), repository semantics,
service orchestration including concurrency and idempotency, handler
registry, and end-to-end HTTP flows.

## Quality gates

```bash
ruff check app/ tests/        # lint
ruff format --check app/ tests/   # formatting
mypy app/ tests/              # static types
```

## Design decisions

- **Storage**: in-memory with defensive deepcopy on every read/write,
  plus optimistic-lock via a `version` field on each order. Swapping for
  Postgres means writing one new `OrderRepository` subclass - no other
  module changes.
- **Concurrency**: per-order `asyncio.Lock` registry. Two events targeting
  the same order are serialized; events for different orders run in
  parallel.
- **Handler extensibility**: `@on(OrderEvent.X)` decorator registers
  handlers at import time. Adding a new rule means writing a new module
  in `app/handlers/`; the service stays unchanged (Open/Closed).
- **Idempotency cache**: in-memory store with no TTL. Production
  deployments should add an eviction policy (Stripe uses 24h) - see
  `app/repositories/idempotency_store.py`.

# Sainapsis Orders — AWS Infrastructure

Terraform configuration that provisions everything needed to run the
order state machine API on AWS Lambda + API Gateway + DynamoDB.

## What gets created

| Resource | Purpose |
|----------|---------|
| ECR repository | Stores the Lambda container image |
| Lambda function | The API compute, container-packaged |
| API Gateway HTTP API | Public HTTPS endpoint |
| 3× DynamoDB tables | Orders, support tickets, idempotency (with TTL) |
| IAM role + policies | Lambda execution + DynamoDB access + X-Ray + logs |
| CloudWatch log group | 7-day retention, structured JSON logs |

Cost: under $0.10/month with light usage thanks to free tier and
PAY_PER_REQUEST DynamoDB billing.

## Prerequisites

- Terraform ≥ 1.5
- AWS CLI configured with credentials (see `aws configure`)
- Docker running
- For AWS Academy: refresh credentials before each session — they
  expire after 4 hours

## Deploy

```bash
./deploy.sh
```

The script does a two-stage apply because Lambda needs the image to
exist in ECR before it can be created:

1. `terraform apply -target=aws_ecr_repository.lambda` — create ECR
2. Build + push the Docker image
3. `terraform apply` — create everything else

After it finishes:

```bash
curl $(terraform output -raw api_url)/health
# {"status":"ok"}
```

Tear down:

```bash
terraform destroy -auto-approve
```

This is important on Academy because credits are limited. Estimated
spend if you forget: ~$0.03/month from ECR storage.
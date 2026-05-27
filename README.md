# Sainapsis Order State Machine

REST API implementing an order processing state machine with optimistic
concurrency, an extensible handler registry, and a clean layered
architecture. Deployable locally or to AWS Lambda + DynamoDB via
Terraform.

> Backend technical assessment for Sainapsis.

## Live deployment

The current build is live on AWS Academy:

```
https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com
```

Try it (sessions on Academy expire every 4 hours; if this URL fails,
the lab has been stopped - see [Deploying to AWS](#deploying-to-aws)
below):

```bash
API=https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com

curl $API/health
curl -X POST $API/orders -H 'content-type: application/json' \
  -d '{"product_ids":["sku-1"],"amount":99.5}'
```

## What it does

Manages orders through an 11-state lifecycle driven by 15 event triggers.
The state machine is strict - events that don't define a transition from
the current state are rejected with HTTP 409. Idempotent retries are
supported via the standard `Idempotency-Key` header. A handler registry
lets new business rules be added by writing a single module; the
example provided creates a support ticket whenever a payment failure
exceeds USD 1,000.

## Architecture

```
app/
├── domain/             # Pure business logic - entities, enums, state machine, exceptions
├── repositories/       # Persistence ports (ABC)
│   ├── in_memory.py    #   in-process implementation, used in tests + local dev
│   └── dynamodb/       #   AWS implementation, used in Lambda
├── services/           # Orchestration: transitions, handler dispatch, retry on conflicts
├── handlers/           # Decorator-registered event handlers (e.g. paymentFailed → ticket)
├── api/                # FastAPI layer: routers, schemas, exception handlers, DI
├── observability.py    # Centralized Powertools logger / tracer / metrics
└── lambda_handler.py   # Mangum adapter - Lambda entrypoint
```

Strict dependency inversion: `api → services → repositories → domain`.
The domain layer depends on nothing from the outer layers, and the
service layer is unchanged between in-memory and DynamoDB backends -
that is the payoff of the Repository pattern + ABC seam.

## State Machine

![Order State Machine](docs/state-machine.png)

- **11 states:** `Pending`, `OnHold`, `PendingPayment`, `Confirmed`, `Processing`, `Shipped`, `Delivered`, `Returning`, `Returned`, `Refunded`, `Cancelled`.
- **15 events:** see [`app/domain/enums.py`](app/domain/enums.py).
- **Universal cancel rule:** any non-terminal state can transition to `Cancelled` via the `orderCancelledByUser` event. The set `{Delivered, Returned, Refunded, Cancelled}` rejects it.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET    | `/health` | Liveness probe |
| POST   | `/orders` | Create order in `Pending` |
| GET    | `/orders` | List all orders |
| GET    | `/orders/{id}` | Fetch one order |
| POST   | `/orders/{id}/events` | Apply event (advances state machine) |

Interactive Swagger docs at `/docs` (local) or
`https://tpbd5wqy1b.execute-api.us-east-1.amazonaws.com/docs` (live).

### Error shape

| Status | When |
|--------|------|
| 404 | Order id does not exist |
| 409 | Event is not a valid transition from the current state |
| 422 | Request body / path param failed validation |

```json
{
  "error": "invalid_transition",
  "message": "Event 'itemDispatched' is not valid from state 'Pending'.",
  "details": { "state": "Pending", "event": "itemDispatched" }
}
```

### Idempotency

`POST /orders/{id}/events` accepts an optional `Idempotency-Key` header
(Stripe convention). The first call with a given key is processed
normally; subsequent calls with the same key return the cached result
without re-applying the transition or re-dispatching handlers. Errors
are not cached so transient failures can be retried.

In the DynamoDB backend, cache entries carry an `expires_at` epoch
attribute consumed by DynamoDB's TTL feature - 24h default, no
eviction code needed.

## Storage backends

The service layer depends on three port interfaces:
`OrderRepository`, `SupportTicketRepository`, `IdempotencyStore`.

Two implementations of each are provided, selected at import time
via the `STORAGE_BACKEND` environment variable:

| Backend | Use case | Concurrency model |
|---------|----------|-------------------|
| `memory` (default) | Tests, local dev | In-process retry on `ConcurrencyError` (effectively serial - the in-memory repo doesn't yield within `process_event`) |
| `dynamodb` | Production / Lambda | Conditional writes (optimistic lock via `version`) with retry |

The service layer is unchanged between the two - adding a new backend
(Redis, Postgres, etc.) means writing one new class implementing the
ABC. See `app/repositories/dynamodb/` for the AWS implementation,
`app/api/deps.py` for the env-var switch.

## Observability

When deployed to Lambda, the app emits:

- **Structured JSON logs** with correlation IDs via Powertools `Logger`.
  The `correlation_id` is the API Gateway request id; downstream logs
  from the service layer inherit it automatically.
- **X-Ray traces** via Powertools `Tracer`, plus AWS-managed
  instrumentation of boto3 / DynamoDB calls.
- **Custom CloudWatch metrics** via Powertools `Metrics` (EMF):
  `OrdersCreated`, `EventsProcessed` (with `event_type`),
  `SupportTicketsCreated`, `OptimisticLockRetries`, `ColdStart`.

Locally, Powertools logs to stderr with the same JSON shape.

## Running locally

### With Python directly

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# http://localhost:8000/docs
```

### With Docker

```bash
docker build -t sainapsis-orders .
docker run -p 8000:8000 sainapsis-orders
```

## Testing

```bash
pytest                       # full suite - 251 tests
pytest tests/unit            # domain + service + repository unit tests
pytest tests/integration     # HTTP-level tests via FastAPI TestClient
```

The suite covers:

- The state machine exhaustively (parametrized over every state × event
  combination - 170 cases).
- Repository semantics for both in-memory and DynamoDB implementations
  (the latter via `moto.server` for HTTP-level mocking that works with
  `aiobotocore`).
- Service orchestration: happy paths, error propagation, the full
  Pending → Delivered lifecycle, idempotency cache hits, retry on
  `ConcurrencyError`.
- Handler registry mechanics, the `paymentFailed` → ticket handler with
  the `$1000` threshold (strict inequality per spec).
- End-to-end HTTP: route matching, schema validation, exception
  handlers mapping domain errors to HTTP status codes.

### Quality gates

```bash
ruff check app/ tests/        # lint
ruff format --check app/ tests/   # formatting
mypy app/ tests/              # static types
```

## Deploying to AWS

Full Terraform configuration in [`infra/`](infra/):

| Resource | Purpose |
|----------|---------|
| ECR repository | Stores the Lambda container image |
| Lambda function | Container-packaged, 512 MB, 30 s timeout |
| API Gateway HTTP API | Public HTTPS endpoint |
| 3× DynamoDB tables | Orders, support tickets, idempotency (with TTL) |
| CloudWatch log group | 7-day retention, structured JSON logs |
| IAM role | See note below |

Estimated cost: under **$0.10/month** with light usage thanks to free
tier and `PAY_PER_REQUEST` DynamoDB billing.

### Prerequisites

- Terraform ≥ 1.5
- AWS CLI configured (`aws sts get-caller-identity` should succeed)
- Docker running
- For AWS Academy: refresh the credentials in `~/.aws/credentials`
  before each session - Academy expires them every 4 hours

### Deploy

```bash
cd infra
./deploy.sh
```

The script handles the chicken-and-egg between Lambda and ECR with a
two-stage apply:

1. `terraform apply -target=aws_ecr_repository.lambda` - create ECR.
2. Build the container image and push to ECR. BuildKit's attestation
   manifests are disabled (`--provenance=false --sbom=false`) because
   Lambda's container runtime rejects them.
3. `terraform apply` - create Lambda, DynamoDB tables, API Gateway,
   IAM permissions, etc.

The final output prints the public API URL:

```bash
curl $(terraform output -raw api_url)/health
```

### Tear down

```bash
cd infra
terraform destroy -auto-approve
```

### AWS Academy IAM caveat

Academy's `voclabs` assumed-role does **not** have `iam:CreateRole`
permission. The production-grade IAM block in `infra/main.tf` (custom
role + least-privilege DynamoDB inline policy + Lambda exec + X-Ray
managed policies) is therefore left as **commented documentation** -
the Lambda uses the pre-existing `LabRole` via the `lambda_role_arn`
variable instead. Outside of Academy, uncomment the IAM block and
point `aws_lambda_function.api.role` at `aws_iam_role.lambda.arn`.


# Architecture

This project implements an order processing state machine as a layered FastAPI
service, packaged as an AWS Lambda container and backed by DynamoDB in the
deployed environment. The same service layer runs locally with in-memory
repositories.

## System Architecture

![Architecture diagram](img/architecture-diagram.png)

## Layered Design

![Layered architecture diagram](img/layered-architecture-diagram.png)

## Key Design Decisions

| Decision | Implementation | Reason |
|---|---|---|
| Strict domain state machine | `app/domain/state_machine.py` | Keeps transition rules framework-free and easy to test. |
| Repository pattern | `app/repositories/base.py` | Isolates database and third-party interactions. |
| DynamoDB optimistic locking | `version` field + conditional writes | Supports concurrent events for different orders and detects conflicting writes. |
| Handler registry | `app/handlers/registry.py` | Makes event-specific business logic extendable. |
| Idempotency key support | `Idempotency-Key` header + DynamoDB TTL table | Allows safe client retries without duplicate side effects. |
| Lambda Powertools | `app/observability.py` | Provides structured logs, metrics, and tracing for AWS evidence. |

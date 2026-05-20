# Sainapsis Order State Machine

A REST API implementing an order processing state machine with concurrent event handling, an extensible event-handler registry, and a clean layered architecture.

> Backend technical assessment for Sainapsis.

## Overview

Production-style implementation of an order lifecycle service built around an explicit state machine. Orders move between **11 states** driven by **15 events**; the REST API exposes a subset of these for the MVP while the state machine module is complete and extensible by design.

**Stack:** Python 3.12 · FastAPI · Pydantic v2 · pytest · ruff · mypy.

## Architecture

A layered architecture with strict dependency inversion: each outer layer depends only on the interface of the one below it. The domain layer is pure - no I/O, no framework - and the rest of the system orbits around it.

```
┌──────────────────────────────────────────────────────────┐
│  Handlers          (FastAPI routers)                     │  ← HTTP boundary
│  - parse + validate requests, map exceptions to HTTP     │
├──────────────────────────────────────────────────────────┤
│  Services          (orchestration)                       │  ← use cases
│  - create_order, process_event                           │
│  - per-order asyncio.Lock for concurrency safety         │
├──────────────────────────────────────────────────────────┤
│  Repositories      (ABCs + in-memory impls)              │  ← persistence boundary
│  - OrderRepository (abstract)                            │
│  - InMemoryOrderRepository (concrete)                    │
├──────────────────────────────────────────────────────────┤
│  Events            (handler registry)                    │  ← extensibility point
│  - @on(OrderEvent.PAYMENT_FAILED) decorator              │
│  - PaymentFailedHandler (amount > $1000 → ticket)        │
├──────────────────────────────────────────────────────────┤
│  Domain            (pure, no I/O, no framework)          │  ← business invariants
│  - OrderState, OrderEvent enums                          │
│  - Order entity                                          │
│  - state_machine.transition()                            │
│  - domain exceptions                                     │
└──────────────────────────────────────────────────────────┘
```

### Why this layering

- **Testability.** Services depend on the repository ABC, so unit tests inject in-memory fakes without touching a database.
- **Domain purity.** The domain layer has zero dependencies on FastAPI, repositories, or anything I/O-related - it's a pure function library that can be reasoned about in isolation.
- **Swappability.** Moving from in-memory storage to PostgreSQL or DynamoDB is a new implementation of `OrderRepository` and a wiring change - no business-logic changes.
- **Extensibility.** Adding a new event-specific side effect (e.g. notify a webhook when an order is shipped) is a new handler registered via decorator - the state-machine and services are untouched.

## State Machine

![Order State Machine](docs/state-machine.png)

- **11 states:** `Pending`, `OnHold`, `PendingPayment`, `Confirmed`, `Processing`, `Shipped`, `Delivered`, `Returning`, `Returned`, `Refunded`, `Cancelled`.
- **15 events:** see [`app/domain/enums.py`](app/domain/enums.py).
- **Universal cancel rule:** any non-terminal state can transition to `Cancelled` via the `orderCancelledByUser` event. Terminal states (`Delivered`, `Returned`, `Refunded`, `Cancelled`) reject it.

## Project Structure

```
sainapsis-order-state-machine-assessment/
├── app/
│   ├── domain/         # Pure: enums, entities, state machine, exceptions
│   ├── repositories/   # Repository ABCs + in-memory impls
│   ├── services/       # Orchestration: create_order, process_event
│   ├── events/         # Handler registry + handlers
│   └── handlers/       # FastAPI routers (REST layer)
├── tests/
│   ├── unit/           # Domain + service tests (no I/O)
│   └── integration/    # API end-to-end tests
├── docs/               # Diagrams and supporting documentation
├── pyproject.toml      # Project metadata, deps, tool configs
└── README.md
```

## Running locally

> Endpoints are not yet exposed. This section will be completed once `v0.4-api` is reached.

```bash
# Setup
python3.12 -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# Quality checks
ruff check .
ruff format --check .
mypy app
pytest
```

## License

MIT - see [LICENSE](LICENSE).

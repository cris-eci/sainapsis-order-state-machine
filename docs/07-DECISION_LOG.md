# Decision Log

Short architecture decision records (ADRs) for the **cross-cutting**
decisions — resilience and simplicity choices that span layers and are easy
to miss in the per-area docs. Structural decisions live in their own docs
([Architecture](01-ARCHITECTURE.md), [State Machine](02-STATE_MACHINE.md),
[AWS Deployment](03-AWS_DEPLOYMENT.md), [Rule Engine](06-RULE_ENGINE.md));
this file captures the ones that were previously only visible in code.

Each entry is **Context → Decision → Trade-off** so the reasoning — and what
was knowingly given up — is explicit.

---

## ADR-01 — Async stack (FastAPI + aioboto3)

**Context.** The service is async end-to-end: async FastAPI handlers and
`aioboto3` for DynamoDB. It is deployed on Lambda, where each container
processes **one request per invocation**.

**Decision.** Keep the stack async for a uniform programming model and so the
same code could later serve concurrent requests outside Lambda (e.g. on a
container/ASGI server).

**Trade-off (honest self-critique).** Inside a single-request Lambda there is
no concurrency to exploit, so async buys little here and adds real
complexity: `aioboto3` async context managers, an async test setup, and a
moto **HTTP server** in tests because `@mock_aws` is incompatible with
`aiobotocore`. A synchronous `boto3` implementation would be simpler and
equally correct for the current deployment. If restarting, I would begin
synchronous and introduce async only where a workload justifies it.
**Status: accepted, with this caveat documented.**

---

## ADR-02 — Side-effect isolation around dispatch

**Context.** Applying an event does two things: it advances and **persists**
the order state (the primary, must-succeed operation), and it runs side
effects via `dispatch` (support tickets, rule actions — secondary).

**Decision.** The state transition is persisted first; the `dispatch` call is
then wrapped in `try/except` in `OrderService._process_event_attempt`. A
failing side effect is logged (`event_side_effect_failed`) but **never rolls
back** an already-persisted transition.

**Trade-off.** This gives **at-most-once** side effects with no automatic
retry: a ticket that fails to create is lost unless re-driven. That is the
right default — a downstream ticketing outage must not corrupt the order's
state. For guaranteed delivery, the next step is the **transactional outbox**
pattern (persist the intent, deliver asynchronously via a queue/Streams).
**Status: accepted; outbox is the documented upgrade path.**

---

## ADR-03 — Registry-as-data over decorator magic (KISS)

**Context.** Event handlers were originally auto-registered with an `@on(event)`
decorator backed by a module-level mutable `_REGISTRY`. A review noted the
code could be "more stupid / KISS" — readable by any developer regardless of
Python familiarity.

**Decision.** Replace the decorator + global registry with an **explicit dict**,
`EVENT_HANDLERS: dict[OrderEvent, list[Handler]]`, wired in one place, and a
`dispatch(...)` that takes the handler map as a parameter (defaulting to the
production wiring).

**Trade-off.** Wiring is now **manual** — adding a handler means adding a line
to the dict instead of "just decorating" a function. In exchange: no
import-time side effects, no global mutable state, no decorator indirection,
and tests pass their own handler map for full isolation (no global to reset).
The rule engine's `OPERATORS` / `ACTIONS` tables follow the same
registry-as-data principle. **Status: accepted; this is the project's guiding
simplicity principle.**

---

## ADR-04 — DynamoDB over a relational database

**Context.** The system needs to persist orders, support tickets,
idempotency records, and business rules, running in a serverless (Lambda)
environment.

**Decision.** Use DynamoDB. Every access pattern is key-value or a simple
indexed lookup: orders by `id`; tickets by `id` and by `order_id` (GSI);
idempotency by `key` (with TTL); rules by `id` and by `trigger_event` (GSI).
No cross-entity joins or multi-row transactions are required.

**Trade-off.** No ad-hoc/analytical queries or joins, and GSIs are
**eventually consistent**. DynamoDB also avoids the connection-pool problem
that a relational DB suffers under Lambda's many short-lived execution
environments, and scales on-demand without capacity planning. If reporting or
complex relational queries became central, an RDBMS (or a read replica /
analytics store fed by Streams) would be reconsidered. **Status: accepted.**

---

## ADR-05 — Bounded optimistic-lock retry

**Context.** Concurrency is handled with optimistic locking: writes carry the
order's `version` and use a DynamoDB conditional write; a conflicting
concurrent write raises `ConcurrencyError`.

**Decision.** The service retries a conflicting event a **bounded** number of
times (`max_concurrency_retries = 5`) with linear backoff
(`retry_base_delay * (attempt + 1)`), retrying **only** `ConcurrencyError`.
After exhaustion it logs `process_event_exhausted_retries` and surfaces the
error (→ HTTP `409`). Each retry is counted as an `OptimisticLockRetries`
metric.

**Trade-off.** Linear backoff (not exponential-with-jitter) is intentional:
contention on a single order is expected to be low, so simple linear backoff
is enough and easier to reason about. Under pathological contention it could
cause more retries than a jittered strategy; the constants are injectable, so
tuning to exponential + jitter is a localized change. **Status: accepted.**

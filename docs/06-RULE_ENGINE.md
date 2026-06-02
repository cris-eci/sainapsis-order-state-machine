# Dynamic Business Rule Engine - Architecture Decisions & Governance

The hard-coded `payment_failed_handler` answers one fixed rule in Python:
*"when a payment fails AND the amount is over $1,000, create a support
ticket."* This document covers the generalization of that idea into a
**data-driven rule engine**: rules become data (rows in DynamoDB) that the
system evaluates at runtime, so adding or changing a rule needs no code
change and no deploy.

It also states **what is built versus what is designed**, and the
security posture - including why **non-repudiation is not satisfied** in the
current system.

## What it does

A rule is data, not code:

```json
{
  "id": "high-value-delivery-issue",
  "trigger_event": "deliveryIssue",
  "when": {
    "all": [
      { "field": "amount", "op": "gt", "value": 1000 },
      { "any": [
        { "field": "product_count", "op": "gte", "value": 3 },
        { "field": "priority", "op": "eq", "value": "high" }
      ] }
    ]
  },
  "then": [
    { "action": "create_ticket", "reason": "high_value_delivery_issue" },
    { "action": "flag_for_review", "severity": "high" }
  ]
}
```

### Evaluation flow

```mermaid
flowchart LR
    A[process_event] --> B[persist order]
    B --> C[dispatch]
    C --> D[rule_engine_handler]
    D --> E[RuleRepository.list_for_event<br/>DynamoDB GSI on trigger_event]
    E --> F[build_facts<br/>order + metadata]
    F --> G{evaluate<br/>recursive AND/OR}
    G -- matches --> H[run actions<br/>create_ticket / flag_for_review]
    G -- no match --> I[skip]
```

The handler plugs into the **existing `dispatch` seam** - the same extension
point the hard-coded handler uses. Nothing in the service layer changed; a
data-driven rule is just another handler wired into `EVENT_HANDLERS`.

## Key design decisions

| Decision | Implementation | Reason / rejected alternative |
|---|---|---|
| Rules as data (JSON/dict), not code | `app/domain/rules.py` (`BusinessRule`) | Serializable, editable without deploy, readable by non-developers. **Rejected:** storing conditions as a string + `eval()` (code-injection surface); a full DSL/Drools (over-engineering for an AND/OR tree). |
| Recursive `evaluate` over an AND/OR tree | `app/domain/rules.py` | ~20 lines, pure, trivially testable; supports arbitrary nesting. |
| Explicit `OPERATORS` and `ACTIONS` tables | `app/domain/rules.py`, `app/handlers/rule_engine_handler.py` | Registry-as-data, no reflection/magic - same pattern as `EVENT_HANDLERS`. |
| Repository pattern for rules | `app/repositories/rule_repository.py` + `dynamodb/rule_repository.py` | Engine depends on the abstraction; rules query a GSI on `trigger_event` instead of a full scan. |
| Defensive evaluation | missing field → `False`; unknown action → log + skip | A malformed or partial rule never breaks a state transition (side effects are already isolated in the service). |
| Wired additively | `EVENT_HANDLERS[DELIVERY_ISSUE]` | The legacy payment handler is untouched; the engine runs alongside it. Migrating the payment rule into a table row is trivial future work. |

## Is it "a system"? Governance posture

When rules stop being hard-coded and become editable, a set of *system*
concerns appear. Here is exactly where each stands:

| Concern | Status | Detail |
|---|---|---|
| **Observability** - which rule fired on which order | ✅ **Implemented** | `rule_engine_handler` emits a `rule_matched` structured log with `rule_id`, `order_id`, `event`, plus CloudWatch metrics (`SupportTicketsCreated`, `OrdersFlaggedForReview`) via Powertools. |
| **Runtime safety** - a bad rule can't crash processing | ✅ **Implemented** | Missing fields and unknown actions degrade gracefully; dispatch failures are caught in the service and never roll back the transition. |
| **Edge validation** - reject malformed rules on input | 🟡 **Designed, not built** | Requires the rules **CRUD API** (`POST/PUT /rules`) with a Pydantic schema that validates the condition tree, operators, and action names *before* a rule reaches storage. Today rules enter via `scripts/seed_rules.py` / `DEFAULT_RULES`, which are trusted. |
| **Versioning / audit** - who changed what rule, when | 🟡 **Designed, not built** | The rules table has no `version` or change history. Design: a `version` attribute + an append-only change log (DynamoDB Streams → audit table). Orders already have an event log; rules would mirror it. |
| **Authorization / RBAC** - who may edit rules | ❌ **Not addressed** | There is no authentication layer at all (see below). Rule edits are unauthenticated. |
| **Safe rollout** - test a rule before activating | 🟡 **Designed, not built** | `BusinessRule` has no `enabled` flag and there is no dry-run path. Design: an `enabled`/`shadow` flag so a rule can be evaluated and logged without running its actions, then promoted. |

## Security & non-repudiation (explicit limitation)

> **Goal:** non-repudiation of rule changes - an actor cannot deny having
> created or modified a business rule.
>
> **Current state: NOT satisfied.** The system has **no identity provider
> and no authentication**. The API Gateway has no authorizer
> (`authorizer_id` is empty in Terraform state), and rules are seeded by a
> script using AWS credentials, not by an identified user. Without a
> verified identity bound to each change, non-repudiation is impossible by
> definition, and RBAC on rule edits cannot exist either.

This is a deliberate scope boundary for the backend assessment. What non-repudiation would require, and where it plugs
into this architecture:

1. **Authentication at the edge** - a JWT/OIDC authorizer (e.g. Amazon
   Cognito) on the existing API Gateway HTTP API. This is a Terraform
   change to the already-deployed gateway, not a rewrite.
2. **Identity on every mutation** - the rules CRUD API records the
   authenticated principal (`sub`/email claims) on each create/update.
3. **Tamper-evident audit** - an append-only audit trail keyed to identity
   and timestamp. DynamoDB Streams → an immutable audit table covers
   traceability; **Amazon QLDB** (cryptographically verifiable, hash-chained
   ledger) would provide true, provable non-repudiation if the requirement
   is strict.

Until that exists, the honest claim is: the system has **traceability of
rule *execution*** (the `rule_matched` logs) but **no traceability or
non-repudiation of rule *authorship***.

## Planned: Rules CRUD API (how rules get created/edited)

Today rules enter the table through `DEFAULT_RULES` + `scripts/seed_rules.py`
(a trusted, code-reviewed path). The next increment turns rules into a
managed REST resource so they can be created and edited at runtime — the
concrete meaning of *"it's a system"*. The design mirrors the existing
orders router (`app/api/routers/orders.py`) layer-for-layer, so there is no
new architecture, only a new resource.

### Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/rules` | Create a rule. The body is schema-validated before it is persisted. |
| `GET` | `/rules` | List rules, optionally filtered by `?trigger_event=`. |
| `GET` | `/rules/{id}` | Fetch one rule. |
| `PUT` | `/rules/{id}` | Replace a rule (creates a new version — see audit). |
| `DELETE` | `/rules/{id}` | Remove a rule. |
| `POST` | `/rules/{id}/evaluate` | **Dry-run**: evaluate the rule against a sample order/metadata and return which actions *would* run, without executing them. Backs the "safe rollout" story. |

### Validation at the edge (the real engineering)

The value is not the form fields — it is rejecting a bad rule *before* it can
reach the engine. A Pydantic schema validates the rule on input and returns
`422` on any violation:

- `trigger_event` must be a valid `OrderEvent`.
- every leaf `op` must exist in `OPERATORS`; every `action` in `ACTIONS`.
- the `when` tree must be well-formed — a recursive model where each node is
  exactly one of `all` / `any` / a leaf `{field, op, value}`.

```python
# Sketch — recursive condition model rejects malformed trees on input.
class Leaf(BaseModel):
    field: str
    op: Literal["eq", "ne", "gt", "gte", "lt", "lte", "in"]
    value: Any

class All(BaseModel):
    all: list["Condition"]

class Any_(BaseModel):
    any: list["Condition"]

Condition = Leaf | All | Any_
```

### Layering / repository

The repository already has `list_for_event` and `save`; the CRUD API adds
`get`, `list_all`, and `delete` to the `RuleRepository` port (and both
implementations). A `RuleService` orchestrates validation + persistence, and
`get_rule_repository` joins `deps.py` next to the existing providers. Swagger
(`/docs`) then *is* the management UI for free — no front-end required.

## Scalability

> Requirement: *"the solution must be scalable into the future."* Scalability
> here is addressed on four axes — compute, data, correctness-under-load, and
> extensibility — plus the honest limits.

| Axis | How it scales | Mechanism |
|---|---|---|
| **Compute** | Horizontally, automatically, to zero | Stateless service on Lambda: each request is an isolated invocation; API Gateway + Lambda concurrency scale with traffic, no servers to size. |
| **Data / throughput** | On-demand, no capacity planning | DynamoDB `PAY_PER_REQUEST`; primary access is O(1) key lookup by `id`; rule lookups use a **GSI query on `trigger_event`**, never a table scan. |
| **Correctness under load** | Many concurrent writers, no global lock | Optimistic concurrency (`version` + conditional writes) + bounded retry; idempotency keys make client retries safe under bursts. |
| **Extensibility** | Add behavior without touching the core | New rules = new rows (no deploy). New operators/actions = one entry in `OPERATORS` / `ACTIONS`. New side effects = a handler wired into the `dispatch` seam. New storage = a new repository impl behind the port. |

**Rule-engine specific:** the engine only loads and evaluates the rules for
the event that just occurred (GSI-scoped), and `all`/`any` short-circuit — so
adding rules for *other* events costs a given request nothing.

**Honest limits and next optimizations:**

- The engine issues **one DynamoDB query per processed event** to load rules.
  Rules change rarely, so the obvious scaling win is a **per-container cache
  with a short TTL** (or a config push), cutting that read to near-zero on hot
  paths. Not built yet — deliberately, to keep the first version simple.
- GSI reads are **eventually consistent**: a rule written seconds ago may lag
  on read. Acceptable for business rules; called out rather than hidden.
- Container-image Lambdas have **cold-start** latency; provisioned concurrency
  is the lever if p99 latency becomes a requirement.

## Summary

| Capability | Built today | Path to production |
|---|---|---|
| Data-driven rule evaluation (AND/OR, actions) | ✅ | - |
| DynamoDB-backed rule storage + seed | ✅ | - |
| Execution observability | ✅ | - |
| Rules CRUD API + edge validation | ❌ | Pydantic-validated REST resource (Swagger = management UI) |
| Rule versioning / change audit | ❌ | `version` attr + Streams audit table |
| AuthN / AuthZ (RBAC) | ❌ | Cognito/OIDC authorizer on API Gateway |
| Non-repudiation of authorship | ❌ | Authenticated identity + QLDB / immutable audit |
| Safe rollout (shadow / `enabled`) | ❌ | `enabled` flag + dry-run evaluation path |

"""RuleRepository - port for loading business rules, plus an in-memory impl.

Rules live behind a repository (like orders and tickets) so the engine
depends on the abstraction, not on where the rules are stored. The
in-memory implementation seeds a default rule set; the DynamoDB
implementation lives under ``app.repositories.dynamodb``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.enums import OrderEvent
from app.domain.rules import BusinessRule

# Default rules, used by the in-memory backend and seeded into DynamoDB by
# ``scripts/seed_rules.py``. This is the single source of truth for the
# rule set so local dev, tests, and the deployed seed stay in sync.
DEFAULT_RULES: list[BusinessRule] = [
    BusinessRule(
        id="high-value-delivery-issue",
        name="A delivery issue on a high-value order needs human review",
        trigger_event=OrderEvent.DELIVERY_ISSUE,
        when={
            "all": [
                {"field": "amount", "op": "gt", "value": 1000},
                {
                    "any": [
                        {"field": "product_count", "op": "gte", "value": 3},
                        {"field": "priority", "op": "eq", "value": "high"},
                    ]
                },
            ]
        },
        then=[
            {
                "action": "create_ticket",
                "reason": "high_value_delivery_issue",
                "priority": "high",
            },
            {"action": "flag_for_review", "severity": "high"},
        ],
    ),
]


class RuleRepository(ABC):
    """Persistence port for BusinessRule."""

    @abstractmethod
    async def list_for_event(self, event: OrderEvent) -> list[BusinessRule]: ...

    @abstractmethod
    async def save(self, rule: BusinessRule) -> None: ...


class InMemoryRuleRepository(RuleRepository):
    """In-memory implementation for tests, local dev, and the assessment runtime."""

    def __init__(self, rules: list[BusinessRule] | None = None) -> None:
        self._rules = list(DEFAULT_RULES) if rules is None else list(rules)

    async def list_for_event(self, event: OrderEvent) -> list[BusinessRule]:
        return [rule for rule in self._rules if rule.trigger_event == event]

    async def save(self, rule: BusinessRule) -> None:
        self._rules.append(rule)

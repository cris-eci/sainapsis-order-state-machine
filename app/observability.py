"""Centralized Powertools instances shared across the application.

Modules that need to log, trace, or emit metrics import from here instead
of instantiating their own clients. This keeps the service name and
namespace consistent and means a single place to change observability
configuration.

Powertools is import-safe outside AWS - it logs to stderr and metrics
are no-ops, so the same code runs in tests and in Lambda without
conditional imports.
"""

from __future__ import annotations

from aws_lambda_powertools import Logger, Metrics, Tracer
from aws_lambda_powertools.metrics import MetricUnit

SERVICE_NAME = "sainapsis-orders"
METRICS_NAMESPACE = "SainapsisOrders"

logger = Logger(service=SERVICE_NAME)
tracer = Tracer(service=SERVICE_NAME)
metrics = Metrics(namespace=METRICS_NAMESPACE, service=SERVICE_NAME)

__all__ = ["MetricUnit", "logger", "metrics", "tracer"]

"""AWS Lambda entrypoint instrumented with Powertools.

The Mangum adapter translates between API Gateway events and the FastAPI
ASGI app. The three Powertools decorators wrap the handler with:

- ``logger.inject_lambda_context``: structured JSON logs with the
  request id of the invocation, automatically attached to every log
  emitted during the request.
- ``tracer.capture_lambda_handler``: AWS X-Ray segment around the
  whole handler so the Lambda shows up on the service map.
- ``metrics.log_metrics``: flushes any custom metrics emitted during
  the request as a CloudWatch EMF log line, and records the cold-start
  metric on the first invocation of each container.
"""

from __future__ import annotations

from typing import Any

from mangum import Mangum

from app.main import app
from app.observability import logger, metrics, tracer
from aws_lambda_powertools.utilities.typing import LambdaContext

_mangum_handler = Mangum(app, lifespan="off")


@logger.inject_lambda_context(
    correlation_id_path='requestContext."requestId"',
    clear_state=True,
)
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    """Lambda handler — delegates to FastAPI via Mangum."""
    return _mangum_handler(event, context)  # type: ignore[arg-type]

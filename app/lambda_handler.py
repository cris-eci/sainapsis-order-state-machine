"""AWS Lambda entrypoint.

Wraps the FastAPI ASGI app with Mangum so AWS Lambda + API Gateway can
invoke it as a Python ``handler(event, context)`` function. This file is
the target referenced from the Lambda container image's ``CMD``.

Local uvicorn / docker-compose ignore this module; they import
``app.main:app`` directly.
"""

from __future__ import annotations

from mangum import Mangum

from app.main import app

handler = Mangum(app, lifespan="off")

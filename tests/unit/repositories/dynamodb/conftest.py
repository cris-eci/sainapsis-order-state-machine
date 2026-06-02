"""Fixtures for DynamoDB repository tests using moto.server.

A single moto HTTP server runs for the whole pytest session
(session-scoped), avoiding port-rebind delays between tests. Tables are
dropped and recreated before each test (function-scoped) so tests stay
isolated without polluting each other's data.

moto's @mock_aws decorator patches botocore's sync HTTP client and is
incompatible with aiobotocore (which aioboto3 uses internally). Running
moto.server in-process gives us a real HTTP endpoint that aiobotocore
can hit cleanly while still returning mocked AWS responses.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator

import aioboto3
import boto3
import pytest
from moto.server import ThreadedMotoServer

ORDERS_TABLE = "test-orders"
TICKETS_TABLE = "test-tickets"
IDEMPOTENCY_TABLE = "test-idempotency"
RULES_TABLE = "test-rules"
ORDER_ID_INDEX = "order_id-index"
TRIGGER_EVENT_INDEX = "trigger_event-index"

_MOTO_PORT = 5099


@pytest.fixture(scope="session")
def _moto_server() -> Iterator[str]:
    """Start one moto HTTP server for the whole test session."""
    server = ThreadedMotoServer(port=_MOTO_PORT)
    server.start()
    yield f"http://localhost:{_MOTO_PORT}"
    server.stop()


@pytest.fixture
def aws_endpoint(_moto_server: str) -> Iterator[str]:
    """Per-test fixture: drop and recreate all tables for isolation."""
    client = boto3.client(
        "dynamodb",
        region_name="us-east-1",
        endpoint_url=_moto_server,
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )

    for table_name in (ORDERS_TABLE, TICKETS_TABLE, IDEMPOTENCY_TABLE, RULES_TABLE):
        with contextlib.suppress(client.exceptions.ResourceNotFoundException):
            client.delete_table(TableName=table_name)

    client.create_table(
        TableName=ORDERS_TABLE,
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    client.create_table(
        TableName=TICKETS_TABLE,
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "id", "AttributeType": "S"},
            {"AttributeName": "order_id", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": ORDER_ID_INDEX,
                "KeySchema": [{"AttributeName": "order_id", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    client.create_table(
        TableName=IDEMPOTENCY_TABLE,
        KeySchema=[{"AttributeName": "key", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "key", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    client.create_table(
        TableName=RULES_TABLE,
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "id", "AttributeType": "S"},
            {"AttributeName": "trigger_event", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": TRIGGER_EVENT_INDEX,
                "KeySchema": [{"AttributeName": "trigger_event", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    yield _moto_server


@pytest.fixture
def session() -> aioboto3.Session:
    """An aioboto3 Session with dummy credentials for the moto server."""
    return aioboto3.Session(
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )

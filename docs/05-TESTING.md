# Testing

The test suite covers the domain state machine, service orchestration,
repositories, handler registry, DynamoDB implementations, and HTTP integration
routes.

## Commands

```bash
pytest
pytest tests/unit
pytest tests/integration
```

Frontend:

```bash
cd web
npm run lint
npm run test
npm run build
```

## Evidence Placeholder

Paste current test output here after running the suite:

```bash
sainapsis-order-state-machine-assessment ❯ pytest                             
==================================================================================== test session starts =====================================================================================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.6.0
rootdir: /home/cris/Documents/projects/sainapsis-order-state-machine/sainapsis-order-state-machine-assessment
configfile: pyproject.toml
testpaths: tests
plugins: env-1.6.0, asyncio-1.3.0, anyio-4.13.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 252 items                                                                                                                                                                          

tests/integration/test_create_order.py ......                                                                                                                                          [  2%]
tests/integration/test_get_orders.py ......                                                                                                                                            [  4%]
tests/integration/test_health.py .                                                                                                                                                     [  5%]
tests/integration/test_process_event.py .........                                                                                                                                      [  8%]
tests/unit/domain/test_state_machine.py .............................................................................................................................................. [ 65%]
............................                                                                                                                                                           [ 76%]
tests/unit/handlers/test_payment_failed_handler.py ....                                                                                                                                [ 77%]
tests/unit/handlers/test_registry.py .....                                                                                                                                             [ 79%]
tests/unit/repositories/dynamodb/test_dynamodb_idempotency_store.py ..                                                                                                                 [ 80%]
tests/unit/repositories/dynamodb/test_dynamodb_order_repository.py .....                                                                                                               [ 82%]
tests/unit/repositories/dynamodb/test_dynamodb_support_ticket_repository.py ...                                                                                                        [ 83%]
tests/unit/repositories/test_idempotency_store.py .....                                                                                                                                [ 85%]
tests/unit/repositories/test_in_memory.py ...........                                                                                                                                  [ 90%]
tests/unit/services/test_order_service.py .........................                                                                                                                    [100%]

==================================================================================== 252 passed in 3.78s =====================================================================================


```


## Coverage Map

| Area | Representative tests |
|---|---|
| State transitions | `tests/unit/domain/test_state_machine.py` |
| Order service orchestration | `tests/unit/services/test_order_service.py` |
| Handler registry | `tests/unit/handlers/test_registry.py` |
| High-value payment failure ticket | `tests/unit/handlers/test_payment_failed_handler.py` |
| In-memory repositories | `tests/unit/repositories/test_in_memory.py` |
| DynamoDB repositories | `tests/unit/repositories/dynamodb/` |
| HTTP routes | `tests/integration/` |
| Frontend state machine helpers | `web/lib/__tests__/state-machine.test.ts` |


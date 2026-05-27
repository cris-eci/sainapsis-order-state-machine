# State Machine

The state machine is the core of the assessment. The implementation lives in
`app/domain/state_machine.py`, with states and events defined in
`app/domain/enums.py`.

## Visual Diagram

This diagram is the conceptual contract of the system: every API event is
validated against these states and transitions before the order is persisted.
It is intentionally shown here even though the frontend also renders a live
state diagram, because this version is the reviewer-facing reference for the
domain rules.

![Order state machine](state-machine.png)

## States

`Pending`, `OnHold`, `PendingPayment`, `Confirmed`, `Processing`, `Shipped`,
`Delivered`, `Returning`, `Returned`, `Refunded`, `Cancelled`.

## Events

`pendingBiometricalVerification`, `noVerificationNeeded`, `paymentFailed`,
`orderCancelled`, `biometricalVerificationSuccessful`, `verificationFailed`,
`orderCancelledByUser`, `paymentSuccessful`, `preparingShipment`,
`itemDispatched`, `itemReceivedByCustomer`, `deliveryIssue`,
`returnInitiatedByCustomer`, `itemReceivedBack`, `refundProcessed`.

## Business Rule: High-Value Payment Failure

When a `paymentFailed` event is processed for an order with `amount > 1000`,
the payment failed handler creates a support ticket through the support ticket
repository.

Implementation:

- Handler: `app/handlers/payment_failed_handler.py`
- Registry: `app/handlers/registry.py`
- Ticket repository port: `app/repositories/support_ticket_repository.py`
- DynamoDB implementation: `app/repositories/dynamodb/support_ticket_repository.py`

The screenshots below are not another copy of the state machine diagram. They
are runtime evidence for the most important event-specific rule: the UI applies
`paymentFailed`, the order transitions to `Cancelled`, DynamoDB receives the
support ticket, and CloudWatch records the handler execution.

### 1. Create A High-Value Order
![Create high-value order](img/30-flow-1-create-order-4999.png)

The order amount is intentionally above the USD 1,000 threshold so the
`paymentFailed` handler has work to do later in the flow.

### 2. Apply `paymentFailed`
![Apply paymentFailed event](img/30-flow-2-apply-payment-failed.png)

The API accepts the event, validates the transition, and moves the order from
`Pending` to `Cancelled`.

### 3. Verify The Ticket In DynamoDB
![DynamoDB support ticket](img/30-flow-3-tickets-table.png)

The ticket item proves the side effect was persisted through the repository
implementation, not only shown in the UI.

### 4. Verify The Handler Log In CloudWatch
![CloudWatch support ticket log](img/30-flow-4-cloudwatch-log-handler.png)

The structured log proves the registered handler executed and emitted
observable evidence with `ticket_id`, `order_id`, `reason`, `amount`, and
`xray_trace_id`.

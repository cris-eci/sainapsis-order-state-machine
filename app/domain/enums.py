"""Domain enums: ORderState and OrderEvent.
All event types that the system handles must be defined here.
StrEnum is used so that members serialize transparently to/from JSON.
"""

from enum import StrEnum


class OrderState(StrEnum):
    """The 11 possible states of an order."""

    PENDING = "Pending"
    ON_HOLD = "OnHold"
    PENDING_PAYMENT = "PendingPayment"
    CONFIRMED = "Confirmed"
    PROCESSING = "Processing"
    SHIPPED = "Shipped"
    DELIVERED = "Delivered"
    RETURNING = "Returning"
    RETURNED = "Returned"
    REFUNDED = "Refunded"
    CANCELLED = "Cancelled"


class OrderEvent(StrEnum):
    """The 15 event triggers that drive transtions in the state machine."""

    # from pending
    PENDING_BIOMETRICAL_VERIFICATION = "pendingBiometricalVerification"
    NO_VERIFICATION_NEEDED = "noVerificationNeeded"
    PAYMENT_FAILED = "paymentFailed"
    ORDER_CANCELLED = "orderCancelled"

    # from on hold
    BIOMETRICAL_VERIFICATION_SUCCESSFUL = "biometricalVerificationSuccessful"
    VERIFICATION_FAILED = "verificationFailed"

    # universal cancel (applies to any non-terminal state)
    ORDER_CANCELLED_BY_CUSTOMER = "orderCancelledByCustomer"

    # forward path
    PAYMENT_SUCCESSFUL = "paymentSuccessful"
    PREPARING_SHIPMENT = "preparingShipment"
    ITEM_DISPATCHED = "itemDispatched"
    ITEM_RECIEVED_BY_CUSTOMER = "itemRecievedByCustomer"
    DELIVERY_ISSUE = "deliveryIssue"

    # returns and refunds
    RETURN_INITIATED_BY_CUSTOMER = "returnInitiatedByCustomer"
    ITEM_RECEIBVED_BACK = "itemReceivedBack"
    REFUND_PROCESSED = "refundProcessed"

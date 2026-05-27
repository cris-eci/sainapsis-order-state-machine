import type { OrderState, OrderEvent } from "./types";

// Mirror of app/domain/state_machine.py. Kept in sync manually.

type TransitionKey = `${OrderState}::${OrderEvent}`;

export const TRANSITIONS: Record<string, OrderState> = {
  "Pending::pendingBiometricalVerification": "OnHold",
  "Pending::noVerificationNeeded": "PendingPayment",
  "Pending::paymentFailed": "Cancelled",
  "Pending::orderCancelled": "Cancelled",
  "OnHold::biometricalVerificationSuccessful": "PendingPayment",
  "OnHold::verificationFailed": "Cancelled",
  "PendingPayment::paymentSuccessful": "Confirmed",
  "PendingPayment::paymentFailed": "Cancelled",
  "Confirmed::preparingShipment": "Processing",
  "Processing::itemDispatched": "Shipped",
  "Shipped::itemReceivedByCustomer": "Delivered",
  "Shipped::deliveryIssue": "OnHold",
  "Delivered::returnInitiatedByCustomer": "Returning",
  "Returning::itemReceivedBack": "Returned",
  "Returned::refundProcessed": "Refunded",
};

const NON_CANCELLABLE_STATES: ReadonlySet<OrderState> = new Set([
  "Delivered",
  "Returned",
  "Refunded",
  "Cancelled",
]);

export function validEventsFrom(state: OrderState): OrderEvent[] {
  const explicit = Object.keys(TRANSITIONS)
    .filter((key) => key.startsWith(`${state}::`))
    .map((key) => key.split("::")[1] as OrderEvent);

  if (
    !NON_CANCELLABLE_STATES.has(state) &&
    !explicit.includes("orderCancelledByUser")
  ) {
    explicit.push("orderCancelledByUser");
  }

  return explicit;
}

export function nextState(state: OrderState, event: OrderEvent): OrderState | null {
  const key: TransitionKey = `${state}::${event}`;
  if (TRANSITIONS[key]) return TRANSITIONS[key];

  if (event === "orderCancelledByUser" && !NON_CANCELLABLE_STATES.has(state)) {
    return "Cancelled";
  }
  return null;
}

// Stable numeric IDs so the diagram can show compact badges instead of long
// event names. Order roughly mirrors the lifecycle: forward path, reverse,
// then cancellation variants.
export const EVENT_NUMBERS: Record<OrderEvent, number> = {
  pendingBiometricalVerification: 1,
  noVerificationNeeded: 2,
  biometricalVerificationSuccessful: 3,
  paymentSuccessful: 4,
  preparingShipment: 5,
  itemDispatched: 6,
  itemReceivedByCustomer: 7,
  deliveryIssue: 8,
  returnInitiatedByCustomer: 9,
  itemReceivedBack: 10,
  refundProcessed: 11,
  paymentFailed: 12,
  verificationFailed: 13,
  orderCancelledByUser: 14,
  orderCancelled: 15,
};

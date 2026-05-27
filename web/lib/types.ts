export const OrderStateValues = [
  "Pending",
  "OnHold",
  "PendingPayment",
  "Confirmed",
  "Processing",
  "Shipped",
  "Delivered",
  "Returning",
  "Returned",
  "Refunded",
  "Cancelled",
] as const;
export type OrderState = (typeof OrderStateValues)[number];

export const OrderEventValues = [
  "pendingBiometricalVerification",
  "noVerificationNeeded",
  "paymentFailed",
  "orderCancelled",
  "biometricalVerificationSuccessful",
  "verificationFailed",
  "orderCancelledByUser",
  "paymentSuccessful",
  "preparingShipment",
  "itemDispatched",
  "itemReceivedByCustomer",
  "deliveryIssue",
  "returnInitiatedByCustomer",
  "itemReceivedBack",
  "refundProcessed",
] as const;
export type OrderEvent = (typeof OrderEventValues)[number];

export interface OrderEventLog {
  event: OrderEvent;
  from_state: OrderState;
  to_state: OrderState;
  occurred_at: string;
  metadata: Record<string, unknown>;
}

export interface Order {
  id: string;
  state: OrderState;
  product_ids: string[];
  amount: number;
  version: number;
  created_at: string;
  updated_at: string;
  events: OrderEventLog[];
}

export interface ErrorResponse {
  error: string;
  message: string;
  details: Record<string, unknown>;
}
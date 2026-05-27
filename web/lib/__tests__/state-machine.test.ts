import { describe, expect, it } from "vitest";

import { nextState, validEventsFrom } from "../state-machine";

describe("state machine frontend mirror", () => {
  it("applies explicit transitions", () => {
    expect(nextState("Pending", "noVerificationNeeded")).toBe("PendingPayment");
    expect(nextState("Pending", "pendingBiometricalVerification")).toBe("OnHold");
    expect(nextState("Pending", "paymentFailed")).toBe("Cancelled");

    expect(nextState("OnHold", "biometricalVerificationSuccessful")).toBe(
      "PendingPayment",
    );
    expect(nextState("PendingPayment", "paymentSuccessful")).toBe("Confirmed");
    expect(nextState("Confirmed", "preparingShipment")).toBe("Processing");
    expect(nextState("Processing", "itemDispatched")).toBe("Shipped");
    expect(nextState("Shipped", "itemReceivedByCustomer")).toBe("Delivered");
    expect(nextState("Shipped", "deliveryIssue")).toBe("OnHold");
  });

  it("keeps explicit orderCancelled from Pending", () => {
    expect(nextState("Pending", "orderCancelled")).toBe("Cancelled");
  });

  it("applies universal orderCancelledByUser only for non-terminal states", () => {
    expect(nextState("Pending", "orderCancelledByUser")).toBe("Cancelled");
    expect(nextState("OnHold", "orderCancelledByUser")).toBe("Cancelled");
    expect(nextState("Processing", "orderCancelledByUser")).toBe("Cancelled");

    expect(nextState("Delivered", "orderCancelledByUser")).toBeNull();
    expect(nextState("Returned", "orderCancelledByUser")).toBeNull();
    expect(nextState("Refunded", "orderCancelledByUser")).toBeNull();
    expect(nextState("Cancelled", "orderCancelledByUser")).toBeNull();
  });

  it("returns null for invalid transitions", () => {
    expect(nextState("Pending", "itemDispatched")).toBeNull();
    expect(nextState("OnHold", "paymentSuccessful")).toBeNull();
  });

  it("exposes valid events from each state", () => {
    expect(validEventsFrom("Pending")).toEqual(
      expect.arrayContaining([
        "pendingBiometricalVerification",
        "noVerificationNeeded",
        "paymentFailed",
        "orderCancelled",
        "orderCancelledByUser",
      ]),
    );

    expect(validEventsFrom("Shipped")).toEqual(
      expect.arrayContaining([
        "itemReceivedByCustomer",
        "deliveryIssue",
        "orderCancelledByUser",
      ]),
    );

    expect(validEventsFrom("Delivered")).toEqual(
      expect.arrayContaining(["returnInitiatedByCustomer"]),
    );
    expect(validEventsFrom("Delivered")).not.toContain("orderCancelledByUser");
  });
});

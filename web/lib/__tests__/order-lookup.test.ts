import { describe, expect, it } from "vitest";

import { canSubmitOrderLookup, resolveOrderLookup } from "../order-lookup";
import type { Order } from "../types";

const orders = [
  { id: "12433150-aee6-47aa-b971-d655c8811197" },
  { id: "abcdef12-1111-2222-3333-444444444444" },
] as Order[];

describe("order lookup", () => {
  it("does not allow accidental 2-3 character prefix matches", () => {
    expect(canSubmitOrderLookup("12")).toBe(false);
    expect(canSubmitOrderLookup("124")).toBe(false);
    expect(resolveOrderLookup("12", orders)).toEqual({
      kind: "too_short",
      minimum: 8,
    });
  });

  it("allows the short id displayed on order cards", () => {
    expect(canSubmitOrderLookup("12433150")).toBe(true);
    expect(resolveOrderLookup("12433150", orders)).toEqual({
      kind: "match",
      id: "12433150-aee6-47aa-b971-d655c8811197",
    });
  });

  it("allows full UUID lookup even when the order is not loaded locally", () => {
    const id = "ffffffff-1111-2222-3333-444444444444";

    expect(canSubmitOrderLookup(id)).toBe(true);
    expect(resolveOrderLookup(id, null)).toEqual({ kind: "full", id });
  });
});

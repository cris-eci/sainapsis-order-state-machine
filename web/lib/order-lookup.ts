import type { Order } from "./types";

export const MIN_LOOKUP_PREFIX_LENGTH = 8;

const FULL_UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export type OrderLookupResult =
  | { kind: "empty" }
  | { kind: "loading" }
  | { kind: "full"; id: string }
  | { kind: "match"; id: string }
  | { kind: "too_short"; minimum: number }
  | { kind: "ambiguous"; count: number }
  | { kind: "not_found" };

export function isFullUuid(value: string): boolean {
  return FULL_UUID_PATTERN.test(value.trim());
}

export function canSubmitOrderLookup(value: string): boolean {
  const trimmed = value.trim();
  return isFullUuid(trimmed) || trimmed.length >= MIN_LOOKUP_PREFIX_LENGTH;
}

export function resolveOrderLookup(
  value: string,
  orders: Order[] | null,
): OrderLookupResult {
  const trimmed = value.trim().toLowerCase();

  if (!trimmed) return { kind: "empty" };

  if (isFullUuid(trimmed)) {
    return { kind: "full", id: trimmed };
  }

  if (trimmed.length < MIN_LOOKUP_PREFIX_LENGTH) {
    return { kind: "too_short", minimum: MIN_LOOKUP_PREFIX_LENGTH };
  }

  if (orders === null) {
    return { kind: "loading" };
  }

  const matches = orders.filter((order) =>
    order.id.toLowerCase().startsWith(trimmed),
  );

  if (matches.length === 1) {
    return { kind: "match", id: matches[0].id };
  }

  if (matches.length > 1) {
    return { kind: "ambiguous", count: matches.length };
  }

  return { kind: "not_found" };
}

import type { Order, OrderEvent, ErrorResponse } from "./types";

const API_PROXY_PATH = "/api";

class ApiError extends Error {
  constructor(
    public status: number,
    public body: ErrorResponse | { detail: unknown },
  ) {
    super(`API ${status}: ${JSON.stringify(body)}`);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_PROXY_PATH}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as ErrorResponse;
    throw new ApiError(response.status, body);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listOrders: () => request<Order[]>("/orders"),
  getOrder: (id: string) => request<Order>(`/orders/${id}`),
  createOrder: (body: { product_ids: string[]; amount: number }) =>
    request<Order>("/orders", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  processEvent: (
    id: string,
    body: { event: OrderEvent; metadata?: Record<string, unknown> },
    idempotencyKey?: string,
  ) =>
    request<Order>(`/orders/${id}/events`, {
      method: "POST",
      body: JSON.stringify(body),
      headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {},
    }),
};

export { ApiError };

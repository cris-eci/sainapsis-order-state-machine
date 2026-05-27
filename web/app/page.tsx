  "use client";

  import { useEffect, useMemo, useState } from "react";
  import { useRouter } from "next/navigation";
  import { api } from "@/lib/api";
  import type { Order, OrderState } from "@/lib/types";
  import { OrderCard } from "@/components/OrderCard";
  import { OrderCardSkeleton } from "@/components/Skeleton";
  import { EmptyState } from "@/components/EmptyState";
  import { clsx } from "clsx";

  const STATE_FILTERS: (OrderState | "All")[] = [
    "All",
    "Pending",
    "PendingPayment",
    "Confirmed",
    "Processing",
    "Shipped",
    "Delivered",
    "Cancelled",
  ];

  export default function HomePage() {
    const router = useRouter();
    const [orders, setOrders] = useState<Order[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [filter, setFilter] = useState<OrderState | "All">("All");
    const [lookupId, setLookupId] = useState("");
    const [lookupError, setLookupError] = useState<string | null>(null);

    useEffect(() => {
      api.listOrders().then(setOrders).catch((e) => setError((e as Error).message));
    }, []);

    const filtered = useMemo(() => {
      if (!orders) return [];
      if (filter === "All") return orders;
      return orders.filter((o) => o.state === filter);
    }, [orders, filter]);

    if (error) {
      return <EmptyState title="Couldn't load orders" description={error} />;
    }

    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Orders</h1>
          <p className="mt-1 text-sm text-fg-muted">
            {orders === null
              ? "Loading..."
              : `${filtered.length} of ${orders.length} order${orders.length === 1 ? "" : "s"}`}
          </p>
        </div>

        <div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setLookupError(null);
              const trimmed = lookupId.trim().toLowerCase();
              if (!trimmed) return;

              // Full UUID format: navigate even if not in the current list
              // (the detail page handles notFound / 422).
              const fullUuid =
                /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
              if (fullUuid.test(trimmed)) {
                router.push(`/orders/${trimmed}`);
                return;
              }

              // Cards display the first 8 chars of the UUID; require at
              // least that many characters to avoid accidental matches
              // ("12" should not jump to a random order).
              if (trimmed.length < 8) {
                setLookupError(
                  "Type at least 8 characters of the ID, or paste the full UUID.",
                );
                return;
              }

              if (orders === null) {
                setLookupError("Orders are still loading, try again in a moment.");
                return;
              }

              const matches = orders.filter((o) =>
                o.id.toLowerCase().startsWith(trimmed),
              );

              if (matches.length === 1) {
                router.push(`/orders/${matches[0].id}`);
                return;
              }

              if (matches.length > 1) {
                setLookupError(
                  `${matches.length} orders match that prefix — type more characters.`,
                );
                return;
              }

              setLookupError(
                "No order matches. Paste the full UUID or the short prefix shown on a card.",
              );
            }}
            className="flex gap-2"
            aria-label="Open order by ID"
          >
            <input
              type="text"
              value={lookupId}
              onChange={(e) => {
                setLookupId(e.target.value);
                if (lookupError) setLookupError(null);
              }}
              placeholder="Open order by ID (UUID or short prefix)…"
              spellCheck={false}
              autoComplete="off"
              className="flex-1 rounded-md border-0 bg-bg px-3 py-2 font-mono text-sm text-fg shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
            />
            <button
              type="submit"
              disabled={!lookupId.trim()}
              className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-fg shadow-sm transition hover:bg-accent-hover disabled:opacity-40 focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg"
            >
              Open
            </button>
          </form>
          {lookupError && (
            <p className="mt-2 text-xs text-rose-600 dark:text-rose-400">
              {lookupError}
            </p>
          )}
        </div>

        <div className="flex gap-1 overflow-x-auto pb-2 -mx-1 px-1">
          {STATE_FILTERS.map((s) => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={clsx(
                "shrink-0 rounded-md px-3 py-1.5 text-sm font-medium transition",
                filter === s ? "bg-fg text-bg" : "text-fg-muted hover:bg-bg-subtle hover:text-fg",
              )}
            >
              {s}
            </button>
          ))}
        </div>

        {orders === null ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => <OrderCardSkeleton key={i} />)}
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState
            title={filter === "All" ? "No orders yet" : `No orders in ${filter}`}
            description={filter === "All" ? "Create your first order to see it appear here." : "Try a different filter or create a new order."}
            action={filter === "All" ? { label: "New order", href: "/orders/new" } : undefined}
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((order) => <OrderCard key={order.id} order={order} />)}
          </div>
        )}
      </div>
    );
  }
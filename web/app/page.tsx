  "use client";

  import { useEffect, useMemo, useState } from "react";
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
    const [orders, setOrders] = useState<Order[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [filter, setFilter] = useState<OrderState | "All">("All");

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
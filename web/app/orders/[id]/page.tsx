"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Order } from "@/lib/types";
import { StateBadge } from "@/components/StateBadge";
import { Timeline } from "@/components/Timeline";
import { EventForm } from "@/components/EventForm";
import { Skeleton } from "@/components/Skeleton";
import { RelativeTime } from "@/components/RelativeTime";
import { StateMachineDiagram } from "@/components/StateMachineDiagram";
import { formatMoney } from "@/lib/format";

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [order, setOrder] = useState<Order | null>(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    api
      .getOrder(id)
      .then(setOrder)
      .catch((e) => {
        const err = e as { status?: number };
        // 422 happens when the path param isn't a valid UUID. From the
        // user's perspective that's the same as the order not existing.
        if (err.status === 404 || err.status === 422) setNotFound(true);
        else console.error(e);
      });
  }, [id]);

  if (notFound) {
    return (
      <div className="space-y-4">
        <Link href="/" className="text-sm text-fg-muted hover:text-fg">
          ← Back
        </Link>
        <div className="rounded-xl border border-border bg-bg-subtle/30 p-8 text-center">
          <p className="text-base font-semibold">Order not found</p>
          <p className="mt-1 text-sm text-fg-muted">
            The order id <code className="font-mono">{id}</code> does not exist.
          </p>
        </div>
      </div>
    );
  }

  if (!order) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-4 w-20" />
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            <Skeleton className="h-32 w-full" />
            <Skeleton className="h-48 w-full" />
          </div>
          <Skeleton className="h-64 w-full" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Link
        href="/"
        className="inline-flex items-center text-sm text-fg-muted transition hover:text-fg"
      >
        ← All orders
      </Link>

      <header className="rounded-xl border border-border bg-bg-subtle/30 p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <code className="font-mono text-xs text-fg-subtle">{order.id}</code>
            <h1 className="mt-2 text-3xl font-semibold tabular-nums tracking-tight">
              {formatMoney(order.amount)}
            </h1>
            <p className="mt-1 text-sm text-fg-muted">
              {order.product_ids.join(", ")}
            </p>
          </div>
          <StateBadge state={order.state} size="md" />
        </div>
        <div className="mt-4 flex flex-wrap gap-x-6 gap-y-1 border-t border-border/50 pt-3 text-xs text-fg-muted">
          <span>
            Created <RelativeTime iso={order.created_at} />
          </span>
          <span>
            Updated <RelativeTime iso={order.updated_at} />
          </span>
          <span>Version {order.version}</span>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="lg:col-span-2">
          <h2 className="mb-4 text-sm font-medium uppercase tracking-wider text-fg-muted">
            Event log
          </h2>
          <Timeline events={order.events} />
        </section>

        <aside className="lg:sticky lg:top-20 lg:self-start">
          <h2 className="mb-4 text-sm font-medium uppercase tracking-wider text-fg-muted">
            Apply event
          </h2>
          <EventForm order={order} onUpdated={setOrder} />
        </aside>
      </div>

      <section className="pt-2">
        <h2 className="mb-4 text-sm font-medium uppercase tracking-wider text-fg-muted">
          State machine
        </h2>
        <StateMachineDiagram currentState={order.state} />
      </section>
    </div>
  );
}

import Link from "next/link";
import type { Order } from "@/lib/types";
import { formatMoney, shortId } from "@/lib/format";
import { StateBadge } from "./StateBadge";
import { RelativeTime } from "./RelativeTime";

export function OrderCard({ order }: { order: Order }) {
  return (
    <Link
      href={`/orders/${order.id}`}
      className="group block rounded-xl border border-border bg-bg-subtle/30 p-4 transition hover:border-border-strong hover:bg-bg-subtle hover:shadow-sm focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-baseline gap-2">
            <code className="font-mono text-xs text-fg-subtle">
              {shortId(order.id)}
            </code>
            <span className="text-xs text-fg-subtle">v{order.version}</span>
          </div>
          <p className="mt-1 text-xl font-semibold tabular-nums tracking-tight">
            {formatMoney(order.amount)}
          </p>
          <p className="mt-1 text-sm text-fg-muted">
            {order.product_ids.length} item
            {order.product_ids.length === 1 ? "" : "s"}
            {order.events.length > 0 && (
              <span>
                {" "}
                · {order.events.length} event
                {order.events.length === 1 ? "" : "s"}
              </span>
            )}
          </p>
        </div>
        <StateBadge state={order.state} />
      </div>
      <div className="mt-4 flex items-center justify-between border-t border-border/50 pt-3 text-xs text-fg-subtle">
        <span>
          Created <RelativeTime iso={order.created_at} />
        </span>
        <span className="opacity-0 transition group-hover:opacity-100">
          View →
        </span>
      </div>
    </Link>
  );
}

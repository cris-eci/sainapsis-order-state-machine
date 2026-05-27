import { clsx } from "clsx";
import type { OrderState } from "@/lib/types";

const STATE_STYLES: Record<OrderState, string> = {
  Pending:
    "bg-amber-50 text-amber-900 ring-amber-600/20 dark:bg-amber-950/40 dark:text-amber-200 dark:ring-amber-400/20",
  OnHold:
    "bg-amber-50 text-amber-900 ring-amber-600/20 dark:bg-amber-950/40 dark:text-amber-200 dark:ring-amber-400/20",
  PendingPayment:
    "bg-amber-50 text-amber-900 ring-amber-600/20 dark:bg-amber-950/40 dark:text-amber-200 dark:ring-amber-400/20",
  Confirmed:
    "bg-indigo-50 text-indigo-900 ring-indigo-600/20 dark:bg-indigo-950/40 dark:text-indigo-200 dark:ring-indigo-400/20",
  Processing:
    "bg-indigo-50 text-indigo-900 ring-indigo-600/20 dark:bg-indigo-950/40 dark:text-indigo-200 dark:ring-indigo-400/20",
  Shipped:
    "bg-indigo-50 text-indigo-900 ring-indigo-600/20 dark:bg-indigo-950/40 dark:text-indigo-200 dark:ring-indigo-400/20",
  Delivered:
    "bg-emerald-50 text-emerald-900 ring-emerald-600/20 dark:bg-emerald-950/40 dark:text-emerald-200 dark:ring-emerald-400/20",
  Returning:
    "bg-slate-100 text-slate-900 ring-slate-600/20 dark:bg-slate-900/40 dark:text-slate-200 dark:ring-slate-400/20",
  Returned:
    "bg-slate-100 text-slate-900 ring-slate-600/20 dark:bg-slate-900/40 dark:text-slate-200 dark:ring-slate-400/20",
  Refunded:
    "bg-emerald-50 text-emerald-900 ring-emerald-600/20 dark:bg-emerald-950/40 dark:text-emerald-200 dark:ring-emerald-400/20",
  Cancelled:
    "bg-rose-50 text-rose-900 ring-rose-600/20 dark:bg-rose-950/40 dark:text-rose-200 dark:ring-rose-400/20",
};

export function StateBadge({
  state,
  size = "sm",
}: {
  state: OrderState;
  size?: "sm" | "md";
}) {
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded-md font-medium ring-1 ring-inset tracking-tight",
        size === "sm" ? "px-2 py-0.5 text-xs" : "px-2.5 py-1 text-sm",
        STATE_STYLES[state],
      )}
    >
      {state}
    </span>
  );
}

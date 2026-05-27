"use client";

import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import type { Order, OrderEvent } from "@/lib/types";
import { validEventsFrom, nextState, EVENT_NUMBERS } from "@/lib/state-machine";
import { StateBadge } from "./StateBadge";

function eventLabel(event: OrderEvent): string {
  // Convert camelCase to a short human label for mobile-friendly option widths.
  return event
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/^./, (c) => c.toUpperCase());
}

function buildEventMetadata(order: Order, event: OrderEvent): Record<string, unknown> {
  const now = new Date();
  const tz =
    typeof Intl !== "undefined"
      ? Intl.DateTimeFormat().resolvedOptions().timeZone
      : "unknown";

  return {
    source: "web-ui",
    event,
    from_state: order.state,
    order_version: order.version,
    submitted_at: now.toISOString(),
    client_tz: tz,
  };
}

export function EventForm({
  order,
  onUpdated,
}: {
  order: Order;
  onUpdated: (next: Order) => void;
}) {
  const valid = validEventsFrom(order.state);
  const [event, setEvent] = useState<OrderEvent | "">(valid[0] ?? "");
  const [openEventMenu, setOpenEventMenu] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const idempotencyKeyRef = useRef<string | null>(null);
  const eventMenuRef = useRef<HTMLDivElement | null>(null);

  const preview = event ? nextState(order.state, event as OrderEvent) : null;

  useEffect(() => {
    // If user changes the action, start with a fresh key.
    idempotencyKeyRef.current = null;
  }, [order.id, event]);

  useEffect(() => {
    function onClickOutside(e: MouseEvent) {
      if (!eventMenuRef.current) return;
      if (!eventMenuRef.current.contains(e.target as Node)) {
        setOpenEventMenu(false);
      }
    }

    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  if (valid.length === 0) {
    return (
      <div className="rounded-xl border border-border bg-bg-subtle/30 p-6 text-center">
        <p className="text-sm font-medium">No further events allowed</p>
        <p className="mt-1 text-xs text-fg-muted">
          The order is in a terminal state.
        </p>
      </div>
    );
  }

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!event) return;

    if (!idempotencyKeyRef.current) {
      idempotencyKeyRef.current =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `idem-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    }

    setSubmitting(true);
    try {
      const metadata = buildEventMetadata(order, event as OrderEvent);
      const updated = await api.processEvent(
        order.id,
        { event: event as OrderEvent, metadata },
        idempotencyKeyRef.current,
      );
      onUpdated(updated);
      toast.success(`Order moved to ${updated.state}`);
      idempotencyKeyRef.current = null;
      const newValid = validEventsFrom(updated.state);
      setEvent(newValid[0] ?? "");
    } catch (e) {
      if (e instanceof ApiError) {
        const body = e.body as { error?: string; message?: string };
        toast.error(body.message ?? `HTTP ${e.status}`, {
          description: body.error ?? undefined,
        });
      } else {
        toast.error((e as Error).message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="space-y-4 rounded-xl border border-border bg-bg-subtle/30 p-5"
    >
      <div>
        <label htmlFor="event" className="text-sm font-medium">
          Event
        </label>
        <div ref={eventMenuRef} className="relative z-40 mt-1.5">
          <button
            id="event"
            type="button"
            aria-haspopup="listbox"
            aria-expanded={openEventMenu}
            onClick={() => setOpenEventMenu((v) => !v)}
            className="flex w-full items-center justify-between rounded-md bg-bg px-3 py-2 text-left text-sm text-fg shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
          >
            <span className="truncate">
              {event ? `${EVENT_NUMBERS[event]}. ${eventLabel(event)}` : "Select event"}
            </span>
            <span className="ml-3 text-fg-subtle">{openEventMenu ? "▲" : "▼"}</span>
          </button>
          {openEventMenu && (
            <ul
              role="listbox"
              className="absolute z-50 mt-1 max-h-60 w-full overflow-auto rounded-md border border-border bg-white py-1 shadow-xl dark:bg-zinc-900"
            >
              {valid.map((e) => (
                <li key={e}>
                  <button
                    type="button"
                    onClick={() => {
                      setEvent(e);
                      setOpenEventMenu(false);
                    }}
                    className="block w-full truncate px-3 py-2 text-left text-sm text-fg hover:bg-bg-subtle"
                  >
                    {EVENT_NUMBERS[e]}. {eventLabel(e)}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        {preview && (
          <p className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-fg-muted">
            <StateBadge state={order.state} /> → <StateBadge state={preview} />
          </p>
        )}
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-fg shadow-sm transition hover:bg-accent-hover disabled:opacity-50 focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg"
      >
        {submitting ? "Applying..." : "Apply event"}
      </button>
    </form>
  );
}

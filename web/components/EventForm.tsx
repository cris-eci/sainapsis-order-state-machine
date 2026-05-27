"use client";

import { useState } from "react";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";
import type { Order, OrderEvent } from "@/lib/types";
import { validEventsFrom, nextState } from "@/lib/state-machine";
import { StateBadge } from "./StateBadge";

export function EventForm({
  order,
  onUpdated,
}: {
  order: Order;
  onUpdated: (next: Order) => void;
}) {
  const valid = validEventsFrom(order.state);
  const [event, setEvent] = useState<OrderEvent | "">(valid[0] ?? "");
  const [metadata, setMetadata] = useState("{}");
  const [idempotencyKey, setIdempotencyKey] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const preview = event ? nextState(order.state, event as OrderEvent) : null;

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

    let parsedMetadata: Record<string, unknown> = {};
    if (metadata.trim()) {
      try {
        parsedMetadata = JSON.parse(metadata);
      } catch {
        toast.error("Metadata must be valid JSON.");
        return;
      }
    }

    setSubmitting(true);
    try {
      const updated = await api.processEvent(
        order.id,
        { event: event as OrderEvent, metadata: parsedMetadata },
        idempotencyKey.trim() || undefined,
      );
      onUpdated(updated);
      toast.success(`Order moved to ${updated.state}`);
      setMetadata("{}");
      setIdempotencyKey("");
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
        <select
          id="event"
          value={event}
          onChange={(e) => setEvent(e.target.value as OrderEvent)}
          className="mt-1.5 block w-full rounded-md border-0 bg-bg px-3 py-2 text-sm shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
        >
          {valid.map((e) => (
            <option key={e} value={e}>
              {e}
            </option>
          ))}
        </select>
        {preview && (
          <p className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-fg-muted">
            <StateBadge state={order.state} /> → <StateBadge state={preview} />
          </p>
        )}
      </div>

      <div>
        <label htmlFor="metadata" className="text-sm font-medium">
          Metadata (JSON)
        </label>
        <textarea
          id="metadata"
          value={metadata}
          onChange={(e) => setMetadata(e.target.value)}
          rows={3}
          spellCheck={false}
          className="mt-1.5 block w-full rounded-md border-0 bg-bg px-3 py-2 font-mono text-xs shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
        />
      </div>

      <div>
        <label htmlFor="idem" className="text-sm font-medium">
          Idempotency-Key
        </label>
        <input
          id="idem"
          type="text"
          value={idempotencyKey}
          onChange={(e) => setIdempotencyKey(e.target.value)}
          placeholder="optional, e.g. retry-1234"
          className="mt-1.5 block w-full rounded-md border-0 bg-bg px-3 py-2 text-sm shadow-sm ring-1 ring-inset ring-border focus:ring-2 focus:ring-inset focus:ring-accent"
        />
        <p className="mt-1 text-xs text-fg-subtle">
          Same key returns cached result; safe to retry.
        </p>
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

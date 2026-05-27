import { useState } from "react";
import type { OrderEventLog } from "@/lib/types";
import { StateBadge } from "./StateBadge";
import { RelativeTime } from "./RelativeTime";

const TECHNICAL_METADATA_KEYS = new Set([
  "source",
  "event",
  "from_state",
  "order_version",
  "submitted_at",
  "client_tz",
]);

function splitMetadata(metadata: Record<string, unknown>) {
  const business: Record<string, unknown> = {};
  const technical: Record<string, unknown> = {};

  for (const [key, value] of Object.entries(metadata)) {
    if (TECHNICAL_METADATA_KEYS.has(key)) {
      technical[key] = value;
    } else {
      business[key] = value;
    }
  }

  return { business, technical };
}

export function Timeline({ events }: { events: OrderEventLog[] }) {
  const [showTechnical, setShowTechnical] = useState(false);

  if (events.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-border bg-bg-subtle/30 px-6 py-12 text-center">
        <p className="text-sm text-fg-muted">No events yet.</p>
        <p className="mt-1 text-xs text-fg-subtle">
          Apply an event to start the timeline.
        </p>
      </div>
    );
  }

  return (
    <ol className="relative space-y-6">
      {events.map((event, idx) => (
        <li key={idx} className="relative pl-8 animate-slide-up">
          {idx < events.length - 1 && (
            <span
              className="absolute left-[11px] top-6 h-full w-px bg-border"
              aria-hidden="true"
            />
          )}
          <span
            className="absolute left-2 top-1.5 size-3 rounded-full bg-accent ring-4 ring-bg"
            aria-hidden="true"
          />
          <div className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
            <div className="min-w-0">
              <p className="text-sm font-medium">{event.event}</p>
              <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs">
                <StateBadge state={event.from_state} />
                <span className="text-fg-subtle">→</span>
                <StateBadge state={event.to_state} />
              </div>
              {(() => {
                const { business, technical } = splitMetadata(event.metadata);
                const hasBusiness = Object.keys(business).length > 0;
                const hasTechnical = Object.keys(technical).length > 0;

                if (!hasBusiness && !hasTechnical) return null;

                return (
                  <div className="mt-2 space-y-2">
                    {hasBusiness && (
                      <pre className="overflow-x-auto rounded-md bg-bg-muted/50 px-2 py-1.5 font-mono text-xs text-fg-muted">
                        {JSON.stringify(business, null, 2)}
                      </pre>
                    )}
                    {hasTechnical && (
                      <>
                        <button
                          type="button"
                          onClick={() => setShowTechnical((v) => !v)}
                          className="text-xs text-fg-subtle underline underline-offset-2 transition hover:text-fg"
                        >
                          {showTechnical
                            ? "Hide technical details"
                            : "Show technical details"}
                        </button>
                        {showTechnical && (
                          <pre className="overflow-x-auto rounded-md bg-bg-muted/40 px-2 py-1.5 font-mono text-xs text-fg-subtle">
                            {JSON.stringify(technical, null, 2)}
                          </pre>
                        )}
                      </>
                    )}
                  </div>
                );
              })()}
            </div>
            <time className="shrink-0 text-xs text-fg-subtle">
              <RelativeTime iso={event.occurred_at} />
            </time>
          </div>
        </li>
      ))}
    </ol>
  );
}

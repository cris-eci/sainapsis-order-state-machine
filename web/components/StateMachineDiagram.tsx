"use client";

import { OrderStateValues, type OrderEvent, type OrderState } from "@/lib/types";

// Node positions laid out as a left-to-right lifecycle with the reverse
// flow on the row below and the Cancelled terminal off to the top-right.
const NODES: Record<OrderState, { x: number; y: number }> = {
  Pending: { x: 280, y: 30 },
  OnHold: { x: 130, y: 110 },
  PendingPayment: { x: 280, y: 110 },
  Cancelled: { x: 560, y: 110 },
  Confirmed: { x: 280, y: 190 },
  Processing: { x: 430, y: 190 },
  Shipped: { x: 580, y: 190 },
  Delivered: { x: 580, y: 270 },
  Returning: { x: 430, y: 270 },
  Returned: { x: 280, y: 270 },
  Refunded: { x: 130, y: 270 },
};

type Edge = { from: OrderState; to: OrderState; event: OrderEvent };

const EDGES: Edge[] = [
  { from: "Pending", to: "OnHold", event: "pendingBiometricalVerification" },
  { from: "Pending", to: "PendingPayment", event: "noVerificationNeeded" },
  { from: "Pending", to: "Cancelled", event: "paymentFailed" },
  { from: "OnHold", to: "PendingPayment", event: "biometricalVerificationSuccessful" },
  { from: "OnHold", to: "Cancelled", event: "verificationFailed" },
  { from: "PendingPayment", to: "Confirmed", event: "paymentSuccessful" },
  { from: "PendingPayment", to: "Cancelled", event: "paymentFailed" },
  { from: "Confirmed", to: "Processing", event: "preparingShipment" },
  { from: "Processing", to: "Shipped", event: "itemDispatched" },
  { from: "Shipped", to: "Delivered", event: "itemReceivedByCustomer" },
  { from: "Shipped", to: "Returning", event: "deliveryIssue" },
  { from: "Delivered", to: "Returning", event: "returnInitiatedByCustomer" },
  { from: "Returning", to: "Returned", event: "itemReceivedBack" },
  { from: "Returned", to: "Refunded", event: "refundProcessed" },
];

const NODE_W = 110;
const NODE_H = 34;

// Returns the line endpoints offset to the rectangle border (not the centers),
// so arrowheads land on the outside edges of each node.
function edgePoints(from: OrderState, to: OrderState) {
  const f = NODES[from];
  const t = NODES[to];
  const dx = t.x - f.x;
  const dy = t.y - f.y;
  const angle = Math.atan2(dy, dx);

  const w = NODE_W / 2;
  const h = NODE_H / 2;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  // Clamp to rect: smaller of horizontal/vertical edge intersection distance.
  const tx = Math.abs(cos) < 1e-6 ? Infinity : w / Math.abs(cos);
  const ty = Math.abs(sin) < 1e-6 ? Infinity : h / Math.abs(sin);
  const dist = Math.min(tx, ty);

  return {
    x1: f.x + cos * (dist + 4),
    y1: f.y + sin * (dist + 4),
    x2: t.x - cos * (dist + 6),
    y2: t.y - sin * (dist + 6),
  };
}

function edgeLabelPosition(from: OrderState, to: OrderState) {
  const f = NODES[from];
  const t = NODES[to];
  const mx = (f.x + t.x) / 2;
  const my = (f.y + t.y) / 2;

  const dx = t.x - f.x;
  const dy = t.y - f.y;
  const len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len;
  const ny = dx / len;

  return { x: mx + nx * 10, y: my + ny * 10 };
}

export function StateMachineDiagram({
  currentState,
}: {
  currentState: OrderState;
}) {
  const reachableStates = new Set(
    EDGES.filter((e) => e.from === currentState).map((e) => e.to),
  );

  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-bg-subtle/30 p-4 sm:p-6">
      <svg
        viewBox="0 0 720 320"
        className="mx-auto block w-full min-w-[640px] max-w-3xl"
        role="img"
        aria-label={`Order state machine, currently in ${currentState}`}
      >
        <defs>
          <marker
            id="arrow-muted"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" fill="rgb(var(--fg-subtle) / 0.6)" />
          </marker>
          <marker
            id="arrow-active"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="7"
            markerHeight="7"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" fill="rgb(var(--accent))" />
          </marker>
        </defs>

        {/* Edges */}
        <g fill="none">
          {EDGES.map((edge, idx) => {
            const p = edgePoints(edge.from, edge.to);
            const isActive = edge.from === currentState;
            return (
              <line
                key={idx}
                x1={p.x1}
                y1={p.y1}
                x2={p.x2}
                y2={p.y2}
                className="transition-colors"
                style={{
                  stroke: isActive
                    ? "rgb(var(--accent))"
                    : "rgb(var(--fg-subtle) / 0.4)",
                }}
                strokeWidth={isActive ? 2 : 1.5}
                markerEnd={
                  isActive ? "url(#arrow-active)" : "url(#arrow-muted)"
                }
              />
            );
          })}
        </g>

        {/* Edge labels */}
        <g>
          {EDGES.map((edge, idx) => {
            const isActive = edge.from === currentState;
            const pos = edgeLabelPosition(edge.from, edge.to);
            return (
              <g key={`label-${idx}`} transform={`translate(${pos.x}, ${pos.y})`}>
                <rect
                  x={-46}
                  y={-8}
                  width={92}
                  height={16}
                  rx={4}
                  ry={4}
                  fill="rgb(var(--bg))"
                  stroke={
                    isActive
                      ? "rgb(var(--accent) / 0.5)"
                      : "rgb(var(--border))"
                  }
                  strokeWidth={0.8}
                />
                <text
                  x={0}
                  y={3}
                  textAnchor="middle"
                  className="text-[8px] font-medium"
                  fill={
                    isActive
                      ? "rgb(var(--accent))"
                      : "rgb(var(--fg-subtle))"
                  }
                  style={{ fontFamily: "var(--font-geist-mono), monospace" }}
                >
                  {edge.event}
                </text>
              </g>
            );
          })}
        </g>

        {/* Nodes */}
        <g>
          {OrderStateValues.map((state) => {
            const pos = NODES[state];
            const isCurrent = state === currentState;
            const isReachable = reachableStates.has(state);
            return (
              <g
                key={state}
                transform={`translate(${pos.x - NODE_W / 2}, ${pos.y - NODE_H / 2})`}
              >
                {isCurrent && (
                  <rect
                    width={NODE_W}
                    height={NODE_H}
                    rx={8}
                    ry={8}
                    className="animate-pulse-subtle"
                    fill="rgb(var(--accent) / 0.2)"
                    transform="translate(-4, -4)"
                    style={{
                      width: NODE_W + 8,
                      height: NODE_H + 8,
                    }}
                  />
                )}
                <rect
                  width={NODE_W}
                  height={NODE_H}
                  rx={6}
                  ry={6}
                  className="transition-colors"
                  style={{
                    fill: isCurrent
                      ? "rgb(var(--accent))"
                      : "rgb(var(--bg))",
                    stroke: isCurrent
                      ? "rgb(var(--accent))"
                      : isReachable
                        ? "rgb(var(--accent) / 0.6)"
                        : "rgb(var(--border))",
                  }}
                  strokeWidth={isCurrent || isReachable ? 1.75 : 1.25}
                />
                <text
                  x={NODE_W / 2}
                  y={NODE_H / 2 + 4}
                  textAnchor="middle"
                  className="text-[11px] font-medium tracking-tight transition-colors"
                  fill={
                    isCurrent
                      ? "rgb(var(--accent-fg))"
                      : isReachable
                        ? "rgb(var(--fg))"
                        : "rgb(var(--fg-muted))"
                  }
                  style={{
                    fontFamily: "var(--font-geist-sans), sans-serif",
                  }}
                >
                  {state}
                </text>
              </g>
            );
          })}
        </g>
      </svg>
      <div className="mt-4 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-xs text-fg-subtle">
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block size-2 rounded-full bg-accent" />
          Current
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block size-2 rounded-full ring-1 ring-accent/60 bg-bg" />
          Reachable next
        </span>
        <span className="text-center">
          Universal cancel: any non-terminal state →{" "}
          <code className="font-mono text-[10px]">orderCancelledByUser</code> →
          Cancelled
        </span>
      </div>
    </div>
  );
}
